variable "project" {
  type        = string
  description = "Prefixo dos recursos"
  default     = "retail-sales"
}

variable "region" {
  type        = string
  description = "Região AWS"
  default     = "us-east-1"
}

variable "subnet_id" {
  type        = string
  description = "Subnet onde o Glue acessa o RDS (precisa de rota até o S3)"
}

variable "db_security_group_id" {
  type        = string
  description = "Security group com acesso ao RDS"
}

variable "db_host" {
  type        = string
  description = "Endpoint do RDS MySQL"
}

variable "db_port" {
  type    = number
  default = 3306
}

variable "db_name" {
  type    = string
  default = "classicmodels"
}

variable "db_username" {
  type = string
}

variable "db_password" {
  type        = string
  description = "Informe por TF_VAR_db_password; nunca versionar"
  sensitive   = true
}

variable "data_lake_bucket" {
  type        = string
  description = "Bucket existente para os dados"
}

variable "scripts_bucket" {
  type        = string
  description = "Bucket existente para o código do job"
}
