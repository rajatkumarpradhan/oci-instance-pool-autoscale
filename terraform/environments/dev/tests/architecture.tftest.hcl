mock_provider "oci" {}

variables {
  tenancy_ocid              = "ocid1.tenancy.oc1..tftestplaceholder"
  compartment_ocid          = "ocid1.compartment.oc1..tftestplaceholder"
  availability_domain       = "Uocm:AP-MUMBAI-1-AD-1"
  subnet_id                 = "ocid1.subnet.oc1.ap-mumbai-1.tftestplaceholder"
  instance_configuration_id = "ocid1.instanceconfiguration.oc1.ap-mumbai-1.tftestplaceholder"
}

run "pool_scales_both_ways" {
  command = apply

  assert {
    condition     = output.pool_surface.pool_size == 2
    error_message = "The pool should start at the minimum size."
  }

  assert {
    condition     = output.pool_surface.min == 2 && output.pool_surface.max == 10
    error_message = "Capacity bounds must reach the autoscaling policy."
  }

  assert {
    condition     = output.pool_surface.rule_count == 2
    error_message = "Expected one scale-out and one scale-in rule."
  }

  assert {
    condition     = output.pool_surface.enabled
    error_message = "Autoscaling must be enabled."
  }

  assert {
    condition     = output.pool_surface.cooldown == 300
    error_message = "Cooldown must reach the configuration."
  }

  assert {
    condition     = output.pool_surface.subnets == 1
    error_message = "The pool needs exactly one placement configuration here."
  }

  assert {
    condition     = one(output.pool_surface.resource_types) == "instancePool"
    error_message = "Autoscaling must target the instance pool."
  }
}

run "sizes_are_configurable" {
  command = apply

  variables {
    min_size = 3
    max_size = 6
  }

  assert {
    condition     = output.pool_surface.min == 3 && output.pool_surface.max == 6
    error_message = "Capacity bounds must follow the variables."
  }
}
