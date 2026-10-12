variable "aws_region" {
  description = "aws region for the project resources"
  type        = string
  default     = "af-south-1"
}

variable "db_username" {
  description = "db master_username for rds"
  type        = string
  default     = "dukkah_admin"

}