resource "aws_s3_object" "glue_code" {
  for_each = toset(["etl_job.py", "transforms.py"])

  bucket      = var.scripts_bucket
  key         = each.value
  source      = "${path.module}/../glue/${each.value}"
  source_hash = filemd5("${path.module}/../glue/${each.value}")
}

resource "aws_glue_catalog_database" "analytics" {
  name = "${replace(var.project, "-", "_")}_analytics"
}

resource "aws_glue_connection" "rds" {
  name = "${var.project}-rds"

  connection_properties = {
    JDBC_CONNECTION_URL = "jdbc:mysql://${var.db_host}:${var.db_port}/${var.db_name}"
    USERNAME            = var.db_username
    PASSWORD            = var.db_password
  }

  physical_connection_requirements {
    availability_zone      = data.aws_subnet.glue.availability_zone
    security_group_id_list = [var.db_security_group_id]
    subnet_id              = data.aws_subnet.glue.id
  }
}

resource "aws_glue_job" "etl" {
  name              = "${var.project}-etl"
  role_arn          = aws_iam_role.glue.arn
  glue_version      = "4.0"
  worker_type       = "G.1X"
  number_of_workers = 2
  timeout           = 5
  connections       = [aws_glue_connection.rds.name]

  command {
    name            = "glueetl"
    python_version  = "3"
    script_location = "s3://${var.scripts_bucket}/${aws_s3_object.glue_code["etl_job.py"].key}"
  }

  default_arguments = {
    "--job-language"        = "python"
    "--enable-job-insights" = "true"
    "--extra-py-files"      = "s3://${var.scripts_bucket}/${aws_s3_object.glue_code["transforms.py"].key}"
    "--glue_connection"     = aws_glue_connection.rds.name
    "--glue_database"       = aws_glue_catalog_database.analytics.name
    "--source_database"     = var.db_name
    "--target_path"         = "s3://${var.data_lake_bucket}/gold"
  }
}

output "glue_job_name" {
  value = aws_glue_job.etl.name
}

output "glue_database_name" {
  value = aws_glue_catalog_database.analytics.name
}
