output "instance_configuration_id" {
  value = module.pool.test_surface.instance_config
}

output "pool_id" {
  value = module.pool.pool_id
}

output "autoscaling_id" {
  value = module.pool.autoscaling_id
}

output "pool_surface" {
  value = module.pool.test_surface
}
