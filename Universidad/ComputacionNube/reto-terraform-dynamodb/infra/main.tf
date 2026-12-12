module "network" {
  source   = "./modules/network"
  prefix   = var.prefix
  region   = var.region
  vpc_cidr = var.vpc_cidr
  azs      = var.azs
}

module "dynamodb" {
  source = "./modules/dynamodb"
  name   = "${var.prefix}-tasks"
}

module "ecr" {
  source  = "./modules/ecr"
  name    = "${var.prefix}-api"
  region  = var.region
  app_dir = "${path.root}/../app"
}

module "alb" {
  source            = "./modules/alb"
  prefix            = var.prefix
  vpc_id            = module.network.vpc_id
  public_subnet_ids = module.network.public_subnet_ids
  app_port          = 8888
}

module "ecs" {
  source             = "./modules/ecs"
  prefix             = var.prefix
  region             = var.region
  vpc_id             = module.network.vpc_id
  private_subnet_ids = module.network.private_subnet_ids
  alb_sg_id          = module.alb.alb_sg_id
  target_group_arn   = module.alb.target_group_arn
  image              = module.ecr.image_uri
  app_port           = 8080
  desired_count      = var.desired_count
  table_name         = module.dynamodb.table_name
  table_arn          = module.dynamodb.table_arn

  # Las Tasks bajan la imagen por los endpoints; sin ellos se quedan en PENDING
  depends_on = [module.network]
}
