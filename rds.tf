resource "aws_db_subnet_group" "main" {
  name       = "dukkah-db-subnet-group"
  subnet_ids = [aws_subnet.db_a.id, aws_subnet.db_b.id]

  tags = {
    Name = "dukkah-db-subnet.group"
  }
}


# Firewall for the RDS instance. No inline ingress: the only inbound
# rule is rds_from_proxy below, which trusts the proxy's group alone.
resource "aws_security_group" "rds" {
  name        = "dukkah-rds-sg"
  description = "sg for rds instance"
  vpc_id      = aws_vpc.main.id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "dukkah-rds-sg"
  }
}


resource "aws_db_instance" "main" {
  identifier     = "dukkah-db"
  engine         = "postgres"
  engine_version = "16"
  instance_class = "db.t4g.micro"

  allocated_storage = 20
  storage_type      = "gp3"
  storage_encrypted = true

  db_name  = "dukkah_inventory"
  username = var.db_username
  password = random_password.db.result

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  publicly_accessible    = false

  multi_az                = true
  backup_retention_period = 7

  skip_final_snapshot = true

  tags = {
    Name = "dukkah-db"
  }
}
