# Guía de Despliegue a Escala Masiva y Balanceo de Carga

**Proyecto**: Password Tester API  
**Propósito**: Arquitecturas de Alta Disponibilidad (HA), Balanceo de Carga con NGINX / HAProxy y Escalamiento Horizontal en Kubernetes / Docker Swarm  

---

## 1. Arquitectura General de Alta Disponibilidad (HA)

En entornos de producción de tráfico masivo (millones de peticiones diarias), la arquitectura desacopla el balanceador de carga del clúster de nodos de cómputo FastAPI. Todos los nodos comparten la carpeta de datos `./data` en modo de **Sólo Lectura (Read-Only)**, garantizando sincronía total del índice $k$-Anonymity sin consumo duplicado de memoria.

```mermaid
graph TD
    Client[Clientes Web / Apps / Microservicios] -->|HTTPS 443| LB[Balanceador de Carga: NGINX / HAProxy]
    
    subgraph Cluster API (Granian ASGI Rust / FastAPI / Docker)
        LB -->|HTTP 8000 / Round Robin| API1[Nodo Granian API 1]
        LB -->|HTTP 8000 / Round Robin| API2[Nodo Granian API 2]
        LB -->|HTTP 8000 / Round Robin| API3[Nodo Granian API 3]
        LB -->|HTTP 8000 / Round Robin| APIN[Nodo Granian API N]
    end

    subgraph Almacenamiento Compartido (Read-Only)
        DATA[(Volumen ./data / PVC ReadOnlyMany)]
        API1 -.-> DATA
        API2 -.-> DATA
        API3 -.-> DATA
        APIN -.-> DATA
    end
```

---

## 2. Opción 1: Despliegue con NGINX (Reverse Proxy + TLS + Load Balancer)

NGINX es ideal para la terminación SSL/TLS, compresión HTTP/2 y distribución de carga en algoritmo *Round-Robin* o *Least Connections*.

### 2.1 Archivo de Configuración de Producción (`nginx.conf`)

Crea el archivo `docker/nginx.conf`:

```nginx
events {
    worker_connections 10240;
    multi_accept on;
    use epoll;
}

http {
    include       mime.types;
    default_type  application/json;

    # Optimización de Socket y E/S
    sendfile        on;
    tcp_nopush      on;
    tcp_nodelay     on;
    keepalive_timeout 65;
    types_hash_max_size 2048;

    # Limitación de Tasa a Nivel Proxy (Protección DoS)
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=100r/s;

    # Clúster de Nodos API (Upstream)
    upstream password_api_cluster {
        least_conn; # Envía tráfico al nodo con menos conexiones activas
        server api_node_1:8000 max_fails=3 fail_timeout=10s;
        server api_node_2:8000 max_fails=3 fail_timeout=10s;
        server api_node_3:8000 max_fails=3 fail_timeout=10s;
        keepalive 64;
    }

    server {
        listen 80;
        server_name api.tudominio.com;
        return 301 https://$host$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name api.tudominio.com;

        # Certificados TLS / SSL (Let's Encrypt / Certbot)
        ssl_certificate     /etc/nginx/certs/fullchain.pem;
        ssl_certificate_key /etc/nginx/certs/privkey.pem;
        ssl_protocols       TLSv1.2 TLSv1.3;
        ssl_ciphers         HIGH:!aNULL:!MD5;
        ssl_prefer_server_ciphers on;

        # Cabeceras de Seguridad Proxy
        add_header X-Frame-Options "DENY" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

        location / {
            limit_req zone=api_limit burst=20 nodelay;
            
            proxy_pass http://password_api_cluster;
            proxy_http_version 1.1;
            proxy_set_header Connection "";
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;

            # Tiempos de Espera
            proxy_connect_timeout 5s;
            proxy_read_timeout 10s;
            proxy_send_timeout 10s;
        }

        # Check de Salud del Load Balancer
        location /lb-health {
            access_log off;
            return 200 '{"status":"healthy"}';
        }
    }
}
```

### 2.2 Docker Compose de Producción con NGINX Multi-Nodo

Crea el archivo `docker/docker-compose.prod-nginx.yml`:

```yaml
version: '3.8'

services:
  nginx_lb:
    image: nginx:alpine
    container_name: nginx_load_balancer
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./certs:/etc/nginx/certs:ro
    depends_on:
      - api_node_1
      - api_node_2
      - api_node_3

  api_node_1:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    container_name: password_api_node_1
    restart: always
    env_file: ../.env
    read_only: true
    tmpfs: [/tmp:rw,noexec,nosuid,nodev]
    volumes: [../data:/app/data:ro]
    deploy:
      resources:
        limits: { cpus: '2.0', memory: 1024M }

  api_node_2:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    container_name: password_api_node_2
    restart: always
    env_file: ../.env
    read_only: true
    tmpfs: [/tmp:rw,noexec,nosuid,nodev]
    volumes: [../data:/app/data:ro]
    deploy:
      resources:
        limits: { cpus: '2.0', memory: 1024M }

  api_node_3:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    container_name: password_api_node_3
    restart: always
    env_file: ../.env
    read_only: true
    tmpfs: [/tmp:rw,noexec,nosuid,nodev]
    volumes: [../data:/app/data:ro]
    deploy:
      resources:
        limits: { cpus: '2.0', memory: 1024M }
```

---

## 3. Opción 2: Despliegue con HAProxy (Máximo Rendimiento & Health Checks Activos)

HAProxy ofrece la latencia de balanceo más baja del mercado ($<0.05 \text{ ms}$) y cuenta con un panel visual de monitoreo en tiempo real.

### 3.1 Archivo de Configuración (`haproxy.cfg`)

Crea el archivo `docker/haproxy.cfg`:

```haproxy
global
    log stdout format raw local0 info
    maxconn 50000
    user haproxy
    group haproxy

defaults
    log     global
    mode    http
    option  httplog
    option  dontlognull
    retries 3
    timeout connect 5000ms
    timeout client  50000ms
    timeout server  50000ms

# Panel Dashboard de Estadísticas en Puerto 9000
listen stats
    bind *:9000
    stats enable
    stats uri /haproxy_stats
    stats refresh 5s
    stats auth admin:password_seguro_123

# Frontend de Tráfico Entrante
frontend http_in
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs/site.pem alpn h2,http/1.1
    redirect scheme https if !{ ssl_fc }
    
    acl is_api path_beg /api/
    use_backend api_nodes if is_api
    default_backend api_nodes

# Backend Clúster con Health Check Activo en GET /health
backend api_nodes
    mode http
    balance roundrobin
    option httpchk GET /health
    http-check expect status 200
    
    server node1 api_node_1:8000 check inter 2000ms fall 3 rise 2
    server node2 api_node_2:8000 check inter 2000ms fall 3 rise 2
    server node3 api_node_3:8000 check inter 2000ms fall 3 rise 2
```

---

## 4. Opción 3: Escalamiento Horizontal Automático en Kubernetes (K8s)

Para clústeres nativos en la nube (AWS EKS, Google GKE, Azure AKS), se utiliza un **HorizontalPodAutoscaler (HPA)** que escala automáticamente los pods entre 3 y 20 réplicas según la carga de CPU/RAM.

### 4.1 Manifest de Despliegue Kubernetes (`k8s-deployment.yaml`)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: password-tester-api-deployment
  namespace: production
  labels:
    app: password-tester-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: password-tester-api
  template:
    metadata:
      labels:
        app: password-tester-api
    spec:
      containers:
      - name: api
        image: tu-registry.com/password-tester-api:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: api-config
        resources:
          requests:
            cpu: "250m"
            memory: "256Mi"
          limits:
            cpu: "2000m"
            memory: "1024Mi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        volumeMounts:
        - name: shared-data
          mountPath: /app/data
          readOnly: true
      volumes:
      - name: shared-data
        persistentVolumeClaim:
          claimName: nfs-data-pvc-readonly
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: password-tester-api-hpa
  namespace: production
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: password-tester-api-deployment
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 75
```

---

## 5. Optimización del Kernel Linux para Tráfico Masivo (`sysctl.conf`)

En el nodo servidor donde corran los balanceadores de carga, se deben aplicar las siguientes optimizaciones a nivel de kernel para permitir más de $100,000$ conexiones concurrentes:

Agrega en `/etc/sysctl.conf` en el servidor host:

```ini
# Aumentar la cola de conexiones socket entrantes
net.core.somaxconn = 65535
net.ipv4.tcp_max_syn_backlog = 65535

# Reutilizar sockets en estado TIME_WAIT
net.ipv4.tcp_tw_reuse = 1

# Ampliar el rango de puertos efímeros para clientes salientes
net.ipv4.ip_local_port_range = 1024 65535

# Deshabilitar almacenamiento en caché de métricas TCP obsoletas
net.ipv4.tcp_no_metrics_save = 1

# Aumentar límites de descriptores de archivos abiertos
fs.file-max = 2097152
```

Aplica con: `sudo sysctl -p`

---

## 6. Comparativa de Opciones de Despliegue Masivo

| Característica | Opción 1: NGINX | Opción 2: HAProxy | Opción 3: Kubernetes (K8s) |
| :--- | :---: | :---: | :---: |
| **Complejidad de Configuración** | Baja / Media | Media | Alta |
| **Latencia de Balanceo Proxy** | $< 0.15 \text{ ms}$ | **$< 0.05 \text{ ms}$** | $< 0.20 \text{ ms}$ |
| **Monitoreo Visual Incluido** | No (Requiere NGINX Plus / Stub Status) | **Sí (Dashboard GUI en :9000)** | Vía Prometheus / Grafana |
| **Auto-Escalamiento Dinámico** | No (Fijo por Docker Compose) | No (Fijo por HAProxy cfg) | **Sí (Auto HPA de 3 a 20 Pods)** |
| **Terminación SSL/TLS & HTTP/2** | **Excelente** | **Excelente** | Vía Ingress NGINX / Traefik |
| **Escenario de Uso Ideal** | Servidores VPS dedicados / Pyme | Entornos de Alta Carga Dedicados | Nube Enterprise / Microservicios |
