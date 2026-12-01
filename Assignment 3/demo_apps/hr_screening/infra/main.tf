terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

resource "aws_kms_key" "data" {
  description         = "TalentRank data key"
  enable_key_rotation = true
}

resource "aws_s3_bucket" "cv_uploads" {
  bucket = "acme-talentrank-cv-uploads"

  tags = {
    data_classification = "personal"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "cv_uploads" {
  bucket = aws_s3_bucket.cv_uploads.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.data.arn
    }
  }
}

resource "aws_s3_bucket_public_access_block" "cv_uploads" {
  bucket                  = aws_s3_bucket.cv_uploads.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_db_instance" "applicants" {
  identifier                  = "talentrank-applicants"
  engine                      = "postgres"
  instance_class              = "db.t3.medium"
  allocated_storage           = 50
  username                    = "talentrank"
  manage_master_user_password = true
  storage_encrypted           = false
  publicly_accessible         = true
  vpc_security_group_ids      = [aws_security_group.db.id]
}

resource "aws_security_group" "db" {
  name        = "talentrank-db"
  description = "PostgreSQL access"
  vpc_id      = var.vpc_id

  ingress {
    description = "PostgreSQL"
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_cloudwatch_log_group" "decisions" {
  name              = "/talentrank/decisions"
  retention_in_days = 30
}

resource "aws_lb" "api" {
  name               = "talentrank-api"
  load_balancer_type = "application"
  subnets            = var.public_subnets
}

resource "aws_lb_target_group" "api" {
  name     = "talentrank-api"
  port     = 8000
  protocol = "HTTP"
  vpc_id   = var.vpc_id
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.api.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = var.certificate_arn

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.api.arn
  }
}
