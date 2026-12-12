resource "oci_core_instance_pool" "pool" {
  compartment_id            = var.compartment_ocid
  instance_configuration_id = var.instance_configuration_id
  display_name              = "autoscaled-pool"
  size                      = var.initial_size

  placement_configurations {
    availability_domain = var.availability_domain
    primary_subnet_id   = var.subnet_id
  }

  freeform_tags = {
    project = "oci-instance-pool-autoscale"
  }
}

resource "oci_autoscaling_auto_scaling_configuration" "pool" {
  compartment_id       = var.compartment_ocid
  display_name         = "pool-autoscale"
  cool_down_in_seconds = var.cool_down_seconds
  is_enabled           = true

  auto_scaling_resources {
    id   = oci_core_instance_pool.pool.id
    type = "instancePool"
  }

  policies {
    capacity {
      min     = var.min_size
      max     = var.max_size
      initial = var.initial_size
    }

    policy_type = "threshold"

    rules {
      display_name = "scale-out-on-cpu"

      metric {
        metric_type = "CPU_UTILIZATION"
        threshold {
          operator = "GT"
          value    = 70
        }
      }

      action {
        type  = "CHANGE_COUNT_BY"
        value = 1
      }
    }

    rules {
      display_name = "scale-out-on-cpu"

      metric {
        metric_type = "CPU_UTILIZATION"
        threshold {
          operator = "LT"
          value    = 20
        }
      }

      action {
        type  = "CHANGE_COUNT_BY"
        value = -1
      }
    }
  }

  freeform_tags = {
    project = "oci-instance-pool-autoscale"
  }
}
