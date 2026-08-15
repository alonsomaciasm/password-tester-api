import math
import zxcvbn
from typing import Dict, Any, List

def calculate_entropy(length: int, pool_size: int) -> float:
    """
    Calcula la entropía de Shannon en bits: E = L * log2(R)
    """
    if length <= 0 or pool_size <= 0:
        return 0.0
    return round(length * math.log2(pool_size), 2)

def detect_pool_size(metrics: Dict[str, Any]) -> int:
    """
    Determina el tamaño del pool de caracteres según las propiedades del string.
    """
    has_lowercase = metrics.get("has_lowercase", False)
    has_uppercase = metrics.get("has_uppercase", False)
    has_digits = metrics.get("has_digits", False)
    has_symbols = metrics.get("has_symbols", False)
    has_unicode = metrics.get("has_unicode", False)

    pool_size = 0
    if has_lowercase:
        pool_size += 26
    if has_uppercase:
        pool_size += 26
    if has_digits:
        pool_size += 10
    if has_symbols:
        pool_size += 33
    if has_unicode:
        pool_size += 128

    return pool_size if pool_size > 0 else 10

def classify_entropy(entropy: float) -> str:
    """
    Clasifica el nivel de fortaleza según la entropía en bits.
    """
    if entropy < 28:
        return "VERY_WEAK"
    elif entropy < 36:
        return "WEAK"
    elif entropy < 60:
        return "MODERATE"
    elif entropy < 128:
        return "STRONG"
    else:
        return "VERY_STRONG"

def get_recommendations(length: int, entropy: float, metrics: Dict[str, bool]) -> List[str]:
    recommendations = []
    if length < 12:
        recommendations.append("Aumenta la longitud a al menos 12-16 caracteres. La longitud aporta más seguridad que los caracteres especiales.")
    if not (metrics["has_lowercase"] and metrics["has_uppercase"]):
        recommendations.append("Mezcla letras mayúsculas y minúsculas para expandir el tamaño del pool.")
    if not metrics["has_digits"]:
        recommendations.append("Incluye números.")
    if not metrics["has_symbols"]:
        recommendations.append("Incluye símbolos o caracteres especiales.")
    if entropy >= 60 and length >= 14:
        recommendations.append("¡Excelente contraseña! Posee una entropía alta y resistente a ataques de fuerza bruta.")
    return recommendations

def analyze_strength(length: int, has_lowercase: bool, has_uppercase: bool, has_digits: bool, has_symbols: bool, has_unicode: bool = False) -> Dict[str, Any]:
    """
    Realiza el análisis de entropía de Shannon sin enviar la contraseña plana.
    """
    metrics = {
        "has_lowercase": has_lowercase,
        "has_uppercase": has_uppercase,
        "has_digits": has_digits,
        "has_symbols": has_symbols,
        "has_unicode": has_unicode
    }
    
    pool_size = detect_pool_size(metrics)
    entropy = calculate_entropy(length, pool_size)
    rating = classify_entropy(entropy)
    
    return {
        "length": length,
        "pool_size": pool_size,
        "entropy_bits": entropy,
        "rating": rating,
        "recommendations": get_recommendations(length, entropy, metrics)
    }

def full_password_assessment(
    length: int,
    has_lowercase: bool,
    has_uppercase: bool,
    has_digits: bool,
    has_symbols: bool,
    has_unicode: bool = False,
    password_sample_for_pattern_only: str = None
) -> Dict[str, Any]:
    """
    Realiza el análisis de entropía matemática y opcionalmente integra zxcvbn 
    para detectar patrones (secuencias, sustituciones leet, palabras comunes).
    """
    base_analysis = analyze_strength(
        length=length,
        has_lowercase=has_lowercase,
        has_uppercase=has_uppercase,
        has_digits=has_digits,
        has_symbols=has_symbols,
        has_unicode=has_unicode
    )

    pattern_warning = None
    pattern_suggestions = []
    crack_time_display = None

    if password_sample_for_pattern_only:
        zres = zxcvbn.zxcvbn(password_sample_for_pattern_only)
        feedback = zres.get("feedback", {})
        pattern_warning = feedback.get("warning")
        pattern_suggestions = feedback.get("suggestions", [])
        crack_time_display = zres.get("crack_times_display", {}).get("offline_slow_hashing_1e4_per_second")

        if zres.get("score", 4) < 2 and base_analysis["rating"] in ["STRONG", "VERY_STRONG"]:
            base_analysis["rating"] = "WEAK_DUE_TO_PATTERNS"
            base_analysis["recommendations"].append("Se detectaron patrones predecibles (secuencias de teclado, diccionario o repeticiones).")

    base_analysis["pattern_warning"] = pattern_warning
    base_analysis["pattern_suggestions"] = pattern_suggestions
    base_analysis["estimated_crack_time"] = crack_time_display
    return base_analysis
