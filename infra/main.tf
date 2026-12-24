terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "4.7.0"
    }
  }
}

provider "docker" {
  host = "unix:///var/run/docker.sock"
}

variable "compose_network" {
  type = string
}

variable "gateway_port" {
  type    = number
  default = 8000
}

resource "docker_image" "nginx" {
  name         = "nginx:1.28-alpine"
  keep_locally = true
}

resource "docker_container" "gateway" {
  name    = "incident-gateway"
  image   = docker_image.nginx.image_id
  restart = "unless-stopped"

  networks_advanced {
    name = var.compose_network
  }

  ports {
    internal = 80
    external = var.gateway_port
    ip       = "127.0.0.1"
  }

  upload {
    file    = "/etc/nginx/conf.d/default.conf"
    content = file("${path.module}/nginx.conf")
  }
}

output "gateway_url" {
  value = "http://127.0.0.1:${var.gateway_port}"
}
