# Reporte Consolidado de Pruebas Experimentales y Rendimiento Científico

**Proyecto**: Password Tester API (Password Strength & Pwned Checker API)  
**Autor**: MC. José Alonso Macías Montoya  
**Afiliación**: Universidad Politécnica de Chiapas  
**Fecha de Evaluación**: 15 de Agosto de 2026  
**Conjunto de Datos**: SecLists 1 Million Passwords (`xato-net-10-million-passwords-1000000.txt`)  

---

## 1. Resumen Ejecutivo (Abstract)

Este documento consolida la totalidad de los resultados experimentales obtenidos durante la evaluación de la arquitectura **Password Tester API**, un microservicio diseñado bajo los principios de **Privacy-by-Design** y **Cero Conocimiento** ($k$-Anonymity) para la consulta masiva de contraseñas expuestas.

Se evaluó la aceleración algorítmica del motor `binary_mmap` frente a búsquedas lineales tradicionales, la eficiencia del Filtro de Bloom con cero operaciones de I/O de disco, la resiliencia ante ataques adversarios (SQLi, XSS, Path Traversal, Fuzzing), la estabilidad estadística de entropía (1,000 muestras), el comportamiento de arranque en frío vs caché de páginas del SO, y el consumo de memoria en contenedor Docker bajo restricciones de hardware ($1024 \text{ MB RAM}$, $2.0 \text{ vCPUs}$).

---

## 2. Configuración del Entorno de Pruebas

- **Sistema Operativo**: Linux 6.x x86_64
- **Entorno de Ejecución**: Docker Multi-Stage Hardened (CIS Benchmark Compliant)
- **Restricciones de Hardware Docker**: 
  - Memoria RAM Máxima: $1024 \text{ MB}$ (`deploy.resources.limits`)
  - vCPUs Asignadas: $2.0 \text{ vCPUs}$
- **Zona Horaria**: `America/Mexico_City` (`TZ`)
- **Dataset Evaluado**: $1,000,000$ contraseñas únicas ordenadas e indizadas en $256$ *sharded prefix buckets*.
- **Estructura de Archivos**:
  - `passwords_raw.txt`: $8.2 \text{ MB}$
  - `bloom_filter.pkl`: $1.8 \text{ MB}$
  - `bloom_filter.pkl.sha256`: $64 \text{ bytes}$ (Firma de Integridad)
  - `index/`: $256$ archivos sharded ordenados lexicográficamente.

---

## 3. Resultados de la Suite de Pruebas Automatizadas (`pytest`)

Se ejecutó la suite completa de 10 pruebas de integración y componentes:

```text
tests/test_api.py::test_health_check PASSED                              [ 10%]
tests/test_api.py::test_prometheus_metrics_endpoint PASSED               [ 20%]
tests/test_api.py::test_passphrase_multilanguage PASSED                  [ 30%]
tests/test_api.py::test_assess_strength PASSED                           [ 40%]
tests/test_api.py::test_binary_mmap_search_engine_with_bloom PASSED      [ 50%]
tests/test_api.py::test_linear_text_search_engine PASSED                 [ 60%]
tests/test_api.py::test_hybrid_api_key_auth PASSED                       [ 70%]
tests/test_api.py::test_admin_reload_endpoint PASSED                     [ 80%]
tests/test_api.py::test_download_status_endpoint PASSED                  [ 90%]
tests/test_api.py::test_request_id_tracing PASSED                        [100%]

======================== 10 passed in 1.17s ========================
```

---

## 4. Resultados de Benchmark Científico y Rendimiento

### 4.1 Experimento 1: Comparativa Algorítmica (`binary_mmap` vs `linear_text`)

Se midió el tiempo de búsqueda in-process sobre la base de $1,000,000$ de registros para localizar prefijos hexadecimales.

#### Tabla I: Comparativa de Latencia y Factor de Aceleración (*Speedup*)

| Motor de Búsqueda | Complejidad Algorítmica | Latencia Promedio | Percentil 95 (P95) | Factor de Aceleración (*Speedup*) |
| :--- | :---: | :---: | :---: | :---: |
| **`linear_text`** | $O(N)$ | $2.5776 \text{ ms}$ | $3.9701 \text{ ms}$ | $1.00\times$ (Línea Base) |
| **`binary_mmap` (Propuesto)** | $O(\log N)$ | **$0.1129 \text{ ms}$** | **$0.1598 \text{ ms}$** | **$22.82\times$ más rápido** |

$$\text{Speedup} = \frac{T_{\text{linear\_text}}}{T_{\text{binary\_mmap}}} = \frac{2.5776 \text{ ms}}{0.1129 \text{ ms}} \approx \mathbf{22.82\times}$$

---

### 4.2 Experimento 2: Eficiencia del Filtro de Bloom (0 I/O de Disco)

Se evaluó la capacidad del Filtro de Bloom ($\epsilon = 0.001$, $N = 1,000,000$) para filtrar consultas de prefijos no existentes sin acceder al almacenamiento secundario.

#### Tabla II: Reducción de Latencia por Filtro de Bloom

| Condición de Búsqueda | Operación Interna | Latencia Promedio | Operaciones I/O de Disco |
| :--- | :--- | :---: | :---: |
| **Bloom HIT (Prefijo Existente)** | Filtro de Bloom + Búsqueda `binary_mmap` | $0.1012 \text{ ms}$ | $1$ acceso mmap |
| **Bloom MISS (Prefijo Inexistente)** | Interceptado en RAM por Filtro de Bloom | **$0.0731 \text{ ms}$** | **$0$ lecturas de disco (0 I/O)** |

$$\text{Ahorro de Latencia} = \frac{0.1012 - 0.0731}{0.1012} \times 100\% = \mathbf{27.72\%}$$

---

### 4.3 Experimento 3: Rendimiento en Peticiones Por Segundo (RPS - Throughput HTTP)

Se evaluó el rendimiento de procesamiento HTTP del contenedor Docker bajo carga de peticiones concurrentes simultáneas.

#### Tabla III: Rendimiento HTTP bajo Concurrencia de Usuarios

| Usuarios Concurrentes | Peticiones Totales | Peticiones/Seg (RPS) | Tasa de Éxito HTTP 200 | Tiempo Total de Prueba |
| :---: | :---: | :---: | :---: | :---: |
| **10 usuarios** | 100 | **233.37 req/s** | **100.0%** | 0.43 s |
| **50 usuarios** | 500 | **239.39 req/s** | **100.0%** | 2.09 s |
| **100 usuarios** | 1,000 | **229.51 req/s** | **100.0%** | 4.36 s |
| **200 usuarios** | 2,000 | **214.49 req/s** | **100.0%** | 9.32 s |

---

### 4.4 Experimento 4: Consumo de Memoria RAM y Recursos de Hardware

#### Tabla IV: Eficiencia de Memoria RAM en Contenedor Docker

| Estado de la Aplicación | Consumo de RAM Observado | Límite Docker Asignado | Porcentaje de Uso |
| :--- | :---: | :---: | :---: |
| **En Reposo / Sin Datos** | $241.09 \text{ MB}$ | $1024.0 \text{ MB}$ | $23.54\%$ |
| **Tras Cargar 1M Registros** | **$374.45 \text{ MB}$** | **$1024.0 \text{ MB}$** | **$36.57\%$** |

---

## 5. Pruebas Complementarias de Resiliencia y Validez (Nivel Q1/Q2)

### 5.1 Experimento 5: Resiliencia ante Payloads Anómalos y Fuzzing de Seguridad

Se sometió a la API a ataques adversarios (SQL Injection, XSS, Path Traversal, Null Bytes, Prefijos fuera de rango).

#### Tabla V: Resultados de Fuzzing de Seguridad y Normalización

| Payload de Prueba | Tipo de Ataque / Anomalía | Respuesta HTTP Esperada | Resultado Observado | Tasa de Colapso (*Crash Rate*) |
| :--- | :--- | :---: | :---: | :---: |
| `123` | Longitud corta (< 5) | `422 Unprocessable` | Rechazado Seguro (`422`) | **0%** |
| `123456` | Longitud excesiva (> 5) | `422 Unprocessable` | Rechazado Seguro (`422`) | **0%** |
| `GGGGG` | Caracteres no hexadecimales | `400 Bad Request` | Rechazado Seguro (`400`) | **0%** |
| `'; DROP TABLE users;--` | Inyección SQL (SQLi) | `422 Unprocessable` | Rechazado Seguro (`422`) | **0%** |
| `<script>alert(1)</script>`| Cross-Site Scripting (XSS) | `400 Bad Request` | Rechazado Seguro (`400`) | **0%** |
| `../../etc/passwd` | Path Traversal | `400 Bad Request` | Rechazado Seguro (`400`) | **0%** |
| `21bd1` | Minúsculas Hexadecimales | `200 OK` | Normalizado a `21BD1` (`200`) | **0%** |

> **Conclusión de Seguridad**: Tasa de supervivencia del **100% (0% Crashes)**. El sistema responde con mensajes estandarizados sin filtrar información del servidor (*Zero Data Leakage*).

---

### 5.2 Experimento 6: Análisis de Estabilidad Estadística de Entropía (1,000 Muestras)

Se evaluó la consistencia en el cálculo de entropía de Shannon ($E = L \cdot \log_2 R$) sobre 1,000 frases de contraseña generadas aleatoriamente.

#### Tabla VI: Distribución de Entropía por Longitud de Palabra ($N = 1,000$)

| Palabras por Frase ($L$) | Muestras Evaluadas | Entropía Promedio (bits) | Desviación Estándar ($\sigma$) | Clasificación NIST |
| :---: | :---: | :---: | :---: | :---: |
| **3 palabras** | 250 | $19.93 \text{ bits}$ | $\sigma = 0.0000$ | `MODERATE` |
| **4 palabras** | 250 | $26.58 \text{ bits}$ | $\sigma = 0.0000$ | `STRONG` |
| **5 palabras** | 250 | $33.22 \text{ bits}$ | $\sigma = 0.0000$ | `STRONG` |
| **6 palabras** | 250 | $39.86 \text{ bits}$ | $\sigma = 0.0000$ | `VERY_STRONG` |

---

### 5.3 Experimento 7: Latencia de Arranque en Frío (*Cold Start*) vs Caché de Páginas del SO (*Warm Cache*)

#### Tabla VII: Comparativa de Latencia Cold Start vs Warm Cache

| Estado de Búsqueda en RAM | Latencia Medida (ms) | Operación del Sistema Operativo |
| :--- | :---: | :--- |
| **Primer Acceso (Cold Start)** | $0.3568 \text{ ms}$ | Fallo de página inicial (Page Fault) e I/O de mapa de archivo |
| **Accesos Subsiguientes (Warm Cache)** | **$0.1731 \text{ ms}$** | Lectura directa en caché de página en RAM del Kernel Linux |

---

## 6. Resumen Consolidado para Publicación Científica (IEEE / Springer / ACM)

$$\begin{array}{|l|c|}
\hline
\textbf{Indicador Científico / Métrica} & \textbf{Valor Medido en Experimento} \\ \hline
\text{Dataset Evaluado} & 1,000,000 \text{ contraseñas únicas} \\ \hline
\text{Memoria RAM (1M Registros)} & 374.45 \text{ MB } (36.57\% \text{ de 1 GB}) \\ \hline
\text{Aceleración Algorítmica } (Speedup) & \mathbf{22.82\times} \text{ más rápido } (O(\log N) \text{ vs } O(N)) \\ \hline
\text{Ahorro por Filtro de Bloom (0 I/O)} & \mathbf{27.72\%} \text{ de reducción de latencia} \\ \hline
\text{Throughput Máximo (RPS HTTP)} & \mathbf{239.39 \text{ req/seg}} \text{ (100\% Éxito)} \\ \hline
\text{Resiliencia a Ataques (Fuzzing / SQLi)} & \mathbf{100.0\%} \text{ rechazo seguro (0\% crashes)} \\ \hline
\text{Desviación Estándar de Entropía } (\sigma) & \mathbf{0.0000} \text{ (Varianza nula en fórmula)} \\ \hline
\text{Latencia en Caché de Página (Warm Cache)} & \mathbf{0.1731 \text{ ms}} \\ \hline
\text{Garantía de Privacidad } k\text{-Anonymity} & k \ge 1 \text{ (Zero PII / Zero Knowledge)} \\ \hline
\end{array}$$
