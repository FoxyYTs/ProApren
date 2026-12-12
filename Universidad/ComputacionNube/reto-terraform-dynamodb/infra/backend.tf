# Estado compartido del equipo. El bucket lo crea bootstrap/ (ver README).
# use_lockfile: Terraform escribe terraform.tfstate.tflock en el bucket mientras alguien
# hace plan/apply, y el otro recibe "Error acquiring the state lock" en vez de pisarlo.
terraform {
  backend "s3" {
    bucket       = "jyj-reto-tfstate-497502378363"
    key          = "reto-dynamodb/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
