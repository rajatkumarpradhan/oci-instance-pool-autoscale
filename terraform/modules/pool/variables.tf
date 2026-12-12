variable "compartment_ocid" {
  type = string
}

variable "availability_domain" {
  type = string
}

variable "subnet_id" {
  type = string
}

variable "instance_configuration_id" {
  type        = string
  description = "An existing instance configuration the pool launches from."
}

variable "min_size" {
  type    = number
  default = 2
}

variable "max_size" {
  type    = number
  default = 10
}

variable "initial_size" {
  type    = number
  default = 2
}

variable "cool_down_seconds" {
  type    = number
  default = 300
}
