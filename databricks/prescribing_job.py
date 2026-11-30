"""
The pipeline as a Databricks job on Delta tables. One file, four tasks, run in this order:

  bronze     the three downloaded extracts, loaded as they are, with the load time
  monitors   checks on the bronze tables. A failed "stop" check raises an error, the task fails,
             and the job ends there, before anything is built on the data
  silver     one row for each prescriber and year; brand payments for each recipient; and the
             five payment features for each recipient, in Spark SQL as in notebook 03
  gold       the tables people read: volume tiers, the brand's share by specialty, the target
             list, and the year-over-year change split into its parts

In Databricks each task is this file with a different --task, and tables are Delta tables in a
schema (--schema workspace.prescribing). On a laptop the same code runs with --format parquet
and --target a folder, which is how the tests run it. Delta itself runs only in Databricks.

Usage on a laptop:
  python databricks/prescribing_job.py --task all --source data/prescribing --target data/prescribing/tables --format parquet
"""
import argparse
import json
import os
import sys
from pathlib import Path


def parse():
    p = argparse.ArgumentParser()
    p.add_argument("--task", required=True, choices=["bronze", "silver", "gold", "monitors", "all"])
    p.add_argument("--source", required=True, help="folder or volume holding the extracts from steps 10 and 11")
    p.add_argument("--settings", default=None, help="settings.json. Default: beside this file's folder")
    p.add_argument("--schema", default=None, help="catalog.schema for Delta tables, in Databricks")
    p.add_argument("--target", default=None, help="folder for tables, on a laptop")
    p.add_argument("--format", default="delta", choices=["delta", "parquet"])
    return p.parse_args()


class Tables:
    """Reads and writes tables by name: a schema in Databricks, a folder on a laptop."""

    def __init__(self, spark, args):
        self.spark, self.args = spark, args

    def write(self, frame, name):
        writer = frame.write.format(self.args.format).mode("overwrite")
        if self.args.schema:
            writer.option("overwriteSchema", "true").saveAsTable(f"{self.args.schema}.{name}")
        else:
            writer.save(str(Path(self.args.target) / name))

    def read(self, name):
        if self.args.schema:
            return self.spark.table(f"{self.args.schema}.{name}")
        return self.spark.read.format(self.args.format).load(str(Path(self.args.target) / name))


def bronze(spark, t, args, settings):
    from pyspark.sql import functions as F
    read = lambda name: spark.read.option("header", True).option("multiLine", True).option("escape", '"').csv(f"{args.source}/{name}")
    for year in (2024, 2023):
        t.write(read(f"part_d_{year}.csv.gz").withColumn("data_year", F.lit(year)).withColumn("loaded_at", F.current_timestamp()), f"bronze_part_d_{year}")
    t.write(read("class_payments_2024.csv.gz").withColumn("loaded_at", F.current_timestamp()), "bronze_class_payments")


def silver(spark, t, args, settings):
    from pyspark.sql import functions as F
    brand = settings["brand"]
    both = t.read("bronze_part_d_2024").unionByName(t.read("bronze_part_d_2023"))
    claims = F.col("Tot_Clms").cast("double")
    prescribers = (both.groupBy("data_year", F.col("Prscrbr_NPI").alias("npi"))
                   .agg(F.first("Prscrbr_Type").alias("specialty"), F.first("Prscrbr_State_Abrvtn").alias("state"), F.sum(claims).alias("class_claims"),
                        F.sum(F.when(F.col("Brnd_Name") == brand["prescribing_brand_name"], claims).otherwise(0.0)).alias("brand_claims"))
                   .withColumn("brand_share", F.col("brand_claims") / F.col("class_claims")))
    t.write(prescribers, "silver_prescribers")
    pay = t.read("bronze_class_payments").withColumn("npi", F.regexp_replace(F.col("Covered_Recipient_NPI"), r"\.0$", "")).withColumn("dollars", F.col("Total_Amount_of_Payment_USDollars").cast("double"))
    t.write(pay.filter(F.col("products").contains(brand["payment_product_name"]) & F.col("npi").isNotNull())
            .groupBy("npi").agg(F.sum("dollars").alias("brand_dollars"), F.count("*").alias("brand_payments")), "silver_brand_payments")
    pay.filter(F.col("npi").isNotNull()).createOrReplaceTempView("payments")           # the five features of notebook 03, on the class's payment rows
    t.write(spark.sql("""
        WITH base AS (SELECT npi, FIRST(Covered_Recipient_Specialty_1) AS specialty, SUM(dollars) AS total_payment_value, COUNT(*) AS payment_frequency,
                             COUNT(DISTINCT Recipient_State) AS n_unique_states FROM payments GROUP BY npi),
             company AS (SELECT npi, Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Name AS company, SUM(dollars) AS company_total
                         FROM payments GROUP BY npi, Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Name),
             top AS (SELECT npi, company AS top_company_name, company_total AS top_company_total
                     FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY npi ORDER BY company_total DESC, company) AS rn FROM company) WHERE rn = 1)
        SELECT b.*, b.total_payment_value / b.payment_frequency AS avg_payment_size, t.top_company_name,
               t.top_company_total / b.total_payment_value AS top_company_share
        FROM base b JOIN top t USING (npi)"""), "silver_recipient_features")


def gold(spark, t, args, settings):
    from pyspark.sql import functions as F
    p = t.read("silver_prescribers")
    now, before = p.filter("data_year = 2024"), p.filter("data_year = 2023")
    q50, q90 = now.approxQuantile("class_claims", [0.5, 0.9], 0.0)          # exact quantiles: prescribers with equal claims share a tier
    tiered = now.withColumn("tier", F.when(F.col("class_claims") > q90, "High (top 10%)").when(F.col("class_claims") > q50, "Middle (next 40%)").otherwise("Low (bottom 50%)"))
    share = lambda keys: tiered.groupBy(*keys).agg(F.count("*").alias("prescribers"), F.sum("class_claims").alias("class_claims"), F.sum("brand_claims").alias("brand_claims")).withColumn("brand_share", F.col("brand_claims") / F.col("class_claims"))
    t.write(share(["tier"]), "gold_volume_tiers")
    t.write(share(["specialty"]), "gold_share_by_specialty")
    t.write(share(["state"]), "gold_share_by_state")
    rule = settings["target_rule"]
    floor = now.approxQuantile("class_claims", [rule["class_volume_at_least_percentile"] / 100], 0.0)[0]
    at_most = F.when(F.col("brand_claims") > 0, F.col("brand_share")).otherwise(F.lit(10.0) / (F.col("class_claims") + 10))
    t.write(now.withColumn("brand_share_at_most", at_most).filter((F.col("class_claims") >= floor) & (F.col("brand_share_at_most") <= rule["brand_share_at_most"]))
            .join(t.read("silver_brand_payments"), "npi", "left"), "gold_target_list")
    a, b = before.select("npi", F.col("class_claims").alias("v0"), F.col("brand_claims").alias("b0"), F.col("brand_share").alias("s0")), now.select("npi", F.col("class_claims").alias("v1"), F.col("brand_claims").alias("b1"), F.col("brand_share").alias("s1"))
    j = a.join(b, "npi", "full")
    t.write(j.agg(F.sum(F.when(F.col("v1").isNull(), -F.col("b0"))).alias("prescribers_who_left_the_file"), F.sum(F.when(F.col("v0").isNull(), F.col("b1"))).alias("prescribers_new_to_the_file"),
                  F.sum((F.col("v1") - F.col("v0")) * F.col("s0")).alias("mix"), F.sum(F.col("v1") * (F.col("s1") - F.col("s0"))).alias("rate"),
                  (F.sum("b1") - F.sum("b0")).alias("change")), "gold_brand_change")


def monitors(spark, t, args, settings):
    from pyspark.sql import functions as F
    config = json.loads(Path(args.settings).with_name("monitors.json").read_text(encoding="utf-8"))
    now, before = t.read("bronze_part_d_2024"), t.read("bronze_part_d_2023")
    keys = ["Prscrbr_NPI", "Brnd_Name", "Gnrc_Name"]
    values = {"prescribing_rows_change": now.count() / before.count() - 1,
              "duplicate_prescriber_drug_rows": (now.count() - now.dropDuplicates(keys).count()) + (before.count() - before.dropDuplicates(keys).count()),
              "npi_not_ten_digits": now.filter(~F.col("Prscrbr_NPI").rlike(r"^\d{10}$")).count(),
              "rows_under_the_publication_floor": now.filter(F.col("Tot_Clms").cast("double") <= 10).count()}
    failed = []
    for m in config["monitors"]:
        if m["name"] in values:
            v = values[m["name"]]
            ok = ("min" not in m or v >= m["min"]) and ("max" not in m or v <= m["max"])
            print(f"{'pass' if ok else 'FAIL'}  {m['name']}: {v}")
            if not ok and m["on_failure"] == "stop":
                failed.append(m["name"])
    if failed:
        raise RuntimeError(f"Stopped by: {', '.join(failed)}")
    return values


TASKS = {"bronze": bronze, "silver": silver, "gold": gold, "monitors": monitors}

if __name__ == "__main__":
    args = parse()
    try:
        here = Path(__file__).resolve().parent
    except NameError:                                       # some Databricks task types run the file without __file__
        here = Path(sys.argv[0]).resolve().parent
    args.settings = args.settings or str(here.parent / "settings.json")
    settings = json.loads(Path(args.settings).read_text(encoding="utf-8"))
    from pyspark.sql import SparkSession
    if "DATABRICKS_RUNTIME_VERSION" in os.environ:          # Databricks gives the session: serverless refuses most session settings
        spark = SparkSession.builder.getOrCreate()
    else:
        spark = SparkSession.builder.appName("prescribing-layer").config("spark.ui.showConsoleProgress", "false").getOrCreate()
    tables = Tables(spark, args)
    for name in (["bronze", "monitors", "silver", "gold"] if args.task == "all" else [args.task]):
        print(f"task: {name}", flush=True)
        TASKS[name](spark, tables, args, settings)
