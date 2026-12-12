module "pool" {
  source = "../../modules/pool"

  compartment_ocid          = var.compartment_ocid
  availability_domain       = var.availability_domain
  subnet_id                 = var.subnet_id
  instance_configuration_id = var.instance_configuration_id
  min_size                  = var.min_size
  max_size                  = var.max_size
  initial_size              = var.min_size
}
