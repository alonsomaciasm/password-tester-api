# Guía de Integración Cliente: Modelo k-Anonymity y Privacy-by-Design

Esta guía explica cómo deben integrarse las aplicaciones cliente (Frontend Web, Apps Móviles iOS/Android, CLIs o Backend Integradores) para consultar la **Password Tester API** respetando los principios de cero conocimiento y **$k$-Anonymity**.

---

## 1. ¿Qué es el Modelo de $k$-Anonymity y Cero Conocimiento?

El modelo de **$k$-Anonymity (k-Anonimato)** aplicado a contraseñas (diseñado originalmente por Troy Hunt para *Have I Been Pwned*) resuelve un dilema fundamental: **¿Cómo verificar si una contraseña ha sido expuesta en filtraciones sin revelarle esa contraseña (ni su hash completo) a la API?**

### 🧠 El Concepto
Una información se considera **$k$-anónima** si un dato específico **no se puede distinguir de al menos $k-1$ otros datos dentro del mismo conjunto**. En lugar de preguntar por un dato único, el cliente solicita un **grupo o "cubeta" de posibles coincidencias** donde la suya queda completamente oculta en la multitud.

### 🛡️ ¿Por qué es matemáticamente imposible que la API conozca la contraseña?
1. **Hashing Unidireccional**: La función SHA-256 no se puede revertir a texto plano.
2. **Anonimato en la Multitud**: Existen más de $1.04$ millones de prefijos hexadecimales posibles. Al recibir un prefijo de 5 caracteres (ej. `21BD1`), **existen miles de millones de contraseñas distintas que generan ese mismo prefijo**.
3. **Cero Conocimiento**: La API responde con la lista de sufijos coincidentes con ese prefijo. **La API jamás sabe cuál de todas las contraseñas de ese grupo pertenecía al usuario**. La comprobación final se hace exclusivamente en el dispositivo del cliente.

---

## 2. Flujo de Trabajo del Cliente (Client-Side Workflow)


El cliente **NUNCA** debe enviar la contraseña en texto plano a la API. Todo el proceso de verificación se realiza siguiendo 4 pasos sencillos:

```mermaid
sequenceDiagram
    autonumber
    actor User as Usuario
    participant Client as Cliente (Web/App)
    participant API as Password Tester API

    User->>Client: 1. Ingresa contraseña ("password123")
    Note over Client: 2. Calcula SHA-256 en su dispositivo<br/>Hash: 21BD10018A45C4D1786A0E7082A81B856C9545465C58C
    Note over Client: 3. Divide en Prefijo (5 chars) y Sufijo (35 chars)<br/>Prefijo: "21BD1"<br/>Sufijo: "0018A45C4D1786A0E7082A81B856C9545465C58C"
    Client->>API: 4. GET /api/v1/pwned/range/21BD1
    API-->>Client: 5. Devuelve lista de sufijos coincidentes y frecuencias
    Note over Client: 6. Compara sufijo local contra lista recibida
    alt Sufijo encontrado en la lista
        Client-->>User: ⚠️ "Contraseña expuesta X veces. ¡Cámbiala!"
    else Sufijo NO encontrado
        Client-->>User:  "Contraseña no encontrada en filtraciones conocidas."
    end
```

---

## 2. Ejemplos de Implementación de Referencia

### 2.1 Ejemplo en JavaScript (Navegador / Frontend Web WebCrypto API)

```javascript
async function checkPasswordPwned(plainPassword) {
    // Step 1: Convertir la contraseña a UTF-8 y calcular hash SHA-256 localmente
    const encoder = new TextEncoder();
    const data = encoder.encode(plainPassword);
    const hashBuffer = await crypto.subtle.digest('SHA-256', data);
    
    // Convertir el buffer a string Hexadecimal en Mayúsculas
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    const fullHash = hashArray.map(b => b.toString(16).padStart(2, '0')).join('').toUpperCase();

    // Step 2: Extraer Prefijo (primeros 5 caracteres) y Sufijo (restantes 35)
    const prefix = fullHash.substring(0, 5);
    const suffix = fullHash.substring(5);

    // Step 3: Consultar únicamente los primeros 5 caracteres a la API
    const response = await fetch(`https://api.tu-dominio.com/api/v1/pwned/range/${prefix}`);
    
    if (!response.ok) {
        throw new Error(`Error en API: ${response.status}`);
    }

    const dataResult = await response.json();
    const suffixes = dataResult.suffixes || {};

    // Step 4: Comparación local en el dispositivo del cliente
    if (suffix in suffixes) {
        const count = suffixes[suffix];
        return {
            isPwned: true,
            prevalenceCount: count,
            message: `⚠️ Contraseña expuesta ${count} veces en filtraciones conocidas.`
        };
    } else {
        return {
            isPwned: false,
            prevalenceCount: 0,
            message: " Contraseña segura: no se encuentra en el diccionario de filtraciones."
        };
    }
}

// Ejemplo de uso:
checkPasswordPwned("password123").then(console.log);
```

---

### 2.2 Ejemplo en Python (Script Cliente / Backend Integrador)

```python
import hashlib
import requests

def check_password_pwned(plain_password: str, api_base_url: str = "http://localhost:8000"):
    # Step 1: Generar SHA-256 local en mayúsculas
    sha256_hash = hashlib.sha256(plain_password.encode("utf-8")).hexdigest().upper()
    
    # Step 2: Extraer Prefijo (5 chars) y Sufijo (35 chars)
    prefix = sha256_hash[:5]
    suffix = sha256_hash[5:]
    
    # Step 3: Petición enviando solo los 5 caracteres
    url = f"{api_base_url}/api/v1/pwned/range/{prefix}"
    response = requests.get(url)
    
    if response.status_code != 200:
        raise Exception(f"Error consultando API: {response.status_code}")
        
    suffixes = response.json().get("suffixes", {})
    
    # Step 4: Comparación local
    if suffix in suffixes:
        count = suffixes[suffix]
        return {
            "is_pwned": True,
            "count": count,
            "message": f"⚠️ Expuesta {count} veces."
        }
    return {
        "is_pwned": False,
        "count": 0,
        "message": " No expuesta."
    }

# Ejemplo de uso:
res = check_password_pwned("admin123")
print(res)
```

---

## 3. Ejemplo de Evaluación de Fortaleza (Sin enviar la contraseña)

Si el cliente desea calcular la **entropía y fortaleza** utilizando la API, debe enviar únicamente las propiedades y longitud de la contraseña:

```javascript
async function assessStrength(password) {
    const payload = {
        length: password.length,
        has_lowercase: /[a-z]/.test(password),
        has_uppercase: /[A-Z]/.test(password),
        has_digits: /[0-9]/.test(password),
        has_symbols: /[^a-zA-Z0-9]/.test(password)
    };

    const response = await fetch('https://api.tu-dominio.com/api/v1/strength/assess', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    return await response.json();
}
```

---

## 4. Buenas Prácticas y Recomendaciones para Desarrolladores Integradores

1. **Jamás enviar contraseñas por parámetro `POST` o `GET` a la API**: Toda aplicación que consuma esta API debe calcular el hash SHA-256 de forma **local** antes de realizar la llamada HTTP.
2. **Uso de WebCrypto API o Librerías Nativas**: Utilizar APIs nativas del lenguaje o navegador (`crypto.subtle` en JS, `java.security.MessageDigest` en Android/Java, `CryptoKit` en iOS/Swift) para garantizar un cálculo de hash rápido y seguro.
3. **Manejar Errores y Degradación Elegante**: Si la API responde con un código `429 Too Many Requests`, la aplicación cliente debe continuar permitiendo la experiencia del usuario e informar temporalmente que la verificación está en pausa.
4. **Propagación de Trazabilidad (`X-Request-ID`)**: Las aplicaciones integradoras pueden incluir la cabecera `X-Request-ID` para correlacionar trazas de auditoría end-to-end.

---

## 5. Integración con Agentes de Inteligencia Artificial (MCP Protocol)

Para integrar las capacidades de auditoría en agentes de IA (Claude, Antigravity, etc.), se puede ejecutar el servidor **MCP (Model Context Protocol)** incluido en `app/mcp_server.py`:

```bash
PYTHONPATH=. python3 app/mcp_server.py
```

### Herramientas MCP Disponibles:
- `assess_password_strength`: Evalúa entropía NIST a partir de metadatos de longitud y juegos de caracteres.
- `check_pwned_k_anonymity`: Consulta la base k-Anonymity mediante el prefijo de 5 caracteres HEX.
- `generate_secure_passphrase`: Genera frases de contraseña seguras multilingües (NIST SP 800-63B).

