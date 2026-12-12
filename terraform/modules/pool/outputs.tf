output "pool_id" {
  value = oci_core_instance_pool.pool.id
}

output "autoscaling_id" {
  value = oci_autoscaling_auto_scaling_configuration.pool.id
}

output "test_surface" {
  value = {
    pool_size       = oci_core_instance_pool.pool.size
    cooldown        = oci_autoscaling_auto_scaling_configuration.pool.cool_down_in_seconds
    enabled         = oci_autoscaling_auto_scaling_configuration.pool.is_enabled
    min             = oci_autoscaling_auto_scaling_configuration.pool.policies[0].capacity[0].min
    max             = oci_autoscaling_auto_scaling_configuration.pool.policies[0].capacity[0].max
    rule_count      = length(oci_autoscaling_auto_scaling_configuration.pool.policies[0].rules)
    subnets         = length(oci_core_instance_pool.pool.placement_configurations)
    instance_config = oci_core_instance_pool.pool.instance_configuration_id
    resource_types  = [oci_autoscaling_auto_scaling_configuration.pool.auto_scaling_resources[0].type]
  }
}
