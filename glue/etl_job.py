"""Job do AWS Glue: MySQL (RDS) -> modelo estrela em Parquet no S3."""
import sys

from awsglue import DynamicFrame
from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

from transforms import QUERIES, SOURCE_TABLES

args = getResolvedOptions(
    sys.argv,
    ["JOB_NAME", "glue_connection", "glue_database", "source_database", "target_path"],
)
glue_context = GlueContext(SparkContext())
spark = glue_context.spark_session
job = Job(glue_context)
job.init(args["JOB_NAME"], args)

# Extract
for table in SOURCE_TABLES:
    glue_context.create_dynamic_frame.from_options(
        connection_type="mysql",
        connection_options={
            "useConnectionProperties": "true",
            "dbtable": f"{args['source_database']}.{table}",
            "connectionName": args["glue_connection"],
        },
        transformation_ctx=table,
    ).toDF().createOrReplaceTempView(table)

# Transform + Load
for name, query in QUERIES.items():
    frame = DynamicFrame.fromDF(spark.sql(query), glue_context, name)
    path = f"{args['target_path']}/{name}/"
    # Carga completa: limpa a saída anterior para uma nova execução não duplicar linhas
    glue_context.purge_s3_path(path, {"retentionPeriod": 0})
    sink = glue_context.getSink(
        connection_type="s3",
        path=path,
        enableUpdateCatalog=True,
        updateBehavior="UPDATE_IN_DATABASE",
        partitionKeys=[],
        compression="snappy",
        transformation_ctx=f"{name}_to_s3",
    )
    sink.setCatalogInfo(catalogDatabase=args["glue_database"], catalogTableName=name)
    sink.setFormat("glueparquet")
    sink.writeFrame(frame)

job.commit()
