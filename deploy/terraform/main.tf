locals {
  labels = {
    "app.kubernetes.io/name"    = "roshan-baaz-mcp"
    "app.kubernetes.io/part-of" = "roshan-mcp"
  }

  base_url_env = {
    for name, cfg in var.instances :
    "ROSHAN_BAAZ__INSTANCES__${upper(name)}__BASE_URL" => cfg.base_url
  }

  config_env = merge(local.base_url_env, {
    "ROSHAN_BAAZ__DEFAULT_INSTANCE" = var.default_instance
    "ROSHAN_BAAZ__LOG_LEVEL"        = var.log_level
  })

  token_env = {
    for name, cfg in var.instances :
    "ROSHAN_BAAZ__INSTANCES__${upper(name)}__TOKEN" => cfg.token
    if cfg.token != ""
  }
}

resource "kubernetes_namespace" "this" {
  metadata {
    name   = var.namespace
    labels = local.labels
  }
}

resource "kubernetes_config_map" "this" {
  metadata {
    name      = "roshan-baaz-mcp-config"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  data = local.config_env
}

resource "kubernetes_secret" "this" {
  metadata {
    name      = "roshan-baaz-mcp-secrets"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }
  type = "Opaque"
  data = local.token_env
}

resource "kubernetes_deployment" "this" {
  metadata {
    name      = "roshan-baaz-mcp"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }

  spec {
    replicas = var.replicas

    selector {
      match_labels = local.labels
    }

    template {
      metadata {
        labels = local.labels
        annotations = {
          "checksum/config" = sha256(jsonencode(local.config_env))
          "checksum/secret" = sha256(jsonencode(local.token_env))
        }
      }

      spec {
        security_context {
          run_as_non_root = true
          run_as_user     = 10001
        }

        container {
          name              = "roshan-baaz-mcp"
          image             = var.image
          image_pull_policy = "IfNotPresent"
          args = [
            "--transport", "streamable-http",
            "--host", "0.0.0.0",
            "--port", "8000",
          ]

          port {
            name           = "http"
            container_port = 8000
          }

          env_from {
            config_map_ref {
              name = kubernetes_config_map.this.metadata[0].name
            }
          }
          env_from {
            secret_ref {
              name = kubernetes_secret.this.metadata[0].name
            }
          }

          resources {
            requests = {
              cpu    = "50m"
              memory = "128Mi"
            }
            limits = {
              cpu    = "500m"
              memory = "256Mi"
            }
          }

          security_context {
            allow_privilege_escalation = false
            read_only_root_filesystem  = true
            capabilities {
              drop = ["ALL"]
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "this" {
  metadata {
    name      = "roshan-baaz-mcp"
    namespace = kubernetes_namespace.this.metadata[0].name
    labels    = local.labels
  }

  spec {
    selector = local.labels
    type     = "ClusterIP"

    port {
      name        = "http"
      port        = 80
      target_port = "http"
      protocol    = "TCP"
    }
  }
}
