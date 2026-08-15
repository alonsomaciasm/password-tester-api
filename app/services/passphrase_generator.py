import secrets
from typing import Dict, Any, List
from app.services.entropy import calculate_entropy, classify_entropy

SPANISH_WORDS = [
    "sol", "luna", "bosque", "rio", "viento", "fuego", "montaña", "nube", "mar", "estrella",
    "reloj", "llave", "puerta", "libro", "camino", "puente", "sombra", "trueno", "cristal", "valle",
    "faro", "jardin", "torre", "cascada", "sendero", "vuelo", "brisa", "relampago", "arena", "selva",
    "arbol", "cielo", "nieve", "roca", "pluma", "hoja", "raiz", "fruta", "planeta", "galaxia",
    "cometa", "volcan", "oceano", "costa", "isla", "playa", "cueva", "cañon", "desierto", "oasis",
    "abismo", "horizonte", "aurora", "crepusculo", "eclipse", "constelacion", "vortex", "refugio", "sendero", "cumbre",
    "glaciar", "manantial", "laguna", "arroyo", "prado", "horizonte", "universo", "cosmos", "tierra", "viento",
    "antorcha", "brujula", "mapa", "escudo", "espada", "casco", "corona", "trono", "anillo", "tesoro",
    "diamante", "esmeralda", "rubi", "zafiro", "perla", "oro", "plata", "bronce", "cobre", "hierro",
    "acero", "cuarzo", "ambar", "marfil", "seda", "terciopelo", "marmol", "granito", "obsidiana", "madera"
]

ENGLISH_WORDS = [
    "sun", "moon", "forest", "river", "wind", "fire", "mountain", "cloud", "sea", "star",
    "clock", "key", "door", "book", "path", "bridge", "shadow", "thunder", "crystal", "valley",
    "beacon", "garden", "tower", "cascade", "trail", "flight", "breeze", "lightning", "sand", "jungle",
    "tree", "sky", "snow", "rock", "feather", "leaf", "root", "fruit", "planet", "galaxy",
    "comet", "volcano", "ocean", "coast", "island", "beach", "cave", "canyon", "desert", "oasis",
    "abyss", "horizon", "aurora", "twilight", "eclipse", "cluster", "vortex", "haven", "ridge", "summit",
    "glacier", "spring", "lagoon", "stream", "meadow", "skyline", "universe", "cosmos", "earth", "gale",
    "torch", "compass", "map", "shield", "sword", "helmet", "crown", "throne", "ring", "treasure",
    "diamond", "emerald", "ruby", "sapphire", "pearl", "gold", "silver", "bronze", "copper", "iron",
    "steel", "quartz", "amber", "ivory", "silk", "velvet", "marble", "granite", "obsidian", "timber"
]

FRENCH_WORDS = [
    "soleil", "lune", "foret", "riviere", "vent", "feu", "montagne", "nuage", "mer", "etoile",
    "horloge", "cle", "porte", "livre", "chemin", "pont", "ombre", "tonnerre", "cristal", "vallee",
    "phare", "jardin", "tour", "cascade", "sentier", "vol", "brise", "eclair", "sable", "jungle",
    "arbre", "ciel", "neige", "roche", "plume", "feuille", "racine", "fruit", "planete", "galaxie",
    "comete", "volcan", "ocean", "cote", "ile", "plage", "grotte", "canyon", "desert", "oasis",
    "abime", "horizon", "aurore", "crepuscule", "eclipse", "constellation", "vortex", "refuge", "sommet", "glacier",
    "source", "lagon", "ruisseau", "prairie", "univers", "cosmos", "terre", "ouragan", "torche", "boussole",
    "carte", "bouclier", "epee", "casque", "couronne", "trone", "bague", "tresor", "diamant", "emeraude",
    "rubis", "saphir", "perle", "or", "argent", "bronze", "cuivre", "fer", "acier", "quartz"
]

GERMAN_WORDS = [
    "sonne", "mond", "wald", "fluss", "wind", "feuer", "berg", "wolke", "meer", "stern",
    "uhr", "schluessel", "tuer", "buch", "weg", "bruecke", "schatten", "donner", "kristall", "tal",
    "leuchtturm", "garten", "turm", "wasserfall", "pfad", "flug", "briese", "blitz", "sand", "dschungel",
    "baum", "himmel", "schnee", "felsen", "feder", "blatt", "wurzel", "frucht", "planet", "galaxie",
    "komet", "vulkan", "ozean", "kueste", "insel", "strand", "hoehle", "schlucht", "wueste", "oase",
    "abgrund", "horizont", "polarlicht", "daemmerung", "finsternis", "wirbel", "zuflucht", "gipfel", "gletscher", "quelle",
    "lagune", "bach", "wiese", "universum", "kosmos", "erde", "sturm", "fackel", "kompass", "karte",
    "schild", "schwert", "helm", "krone", "thron", "ring", "schatz", "diamant", "smaragd", "rubin",
    "saphir", "perle", "gold", "silber", "bronze", "kupfer", "eisen", "stahl", "quarz", "bernstein"
]

PORTUGUESE_WORDS = [
    "sol", "lua", "floresta", "rio", "vento", "fogo", "montanha", "nuvem", "mar", "estrela",
    "relogio", "chave", "porta", "livro", "caminho", "ponte", "sombra", "trovao", "cristal", "vale",
    "farol", "jardim", "torre", "cascata", "trilha", "voo", "brisa", "relampago", "areia", "selva",
    "arvore", "ceu", "neve", "rocha", "pena", "folha", "raiz", "fruta", "planeta", "galaxia",
    "cometa", "vulcao", "oceano", "costa", "ilha", "praia", "caverna", "deserto", "oasis", "abismo",
    "horizonte", "aurora", "crepusculo", "eclipse", "constelacao", "vortex", "refugio", "cume", "glaciar", "nascente",
    "lagoa", "riacho", "prado", "universo", "cosmos", "terra", "tempestade", "tocha", "bussola", "mapa",
    "escudo", "espada", "capacete", "coroa", "trono", "anel", "tesouro", "diamante", "esmeralda", "rubi",
    "safira", "perola", "ouro", "prata", "bronze", "cobre", "ferro", "aco", "quartzo", "ambar"
]

LANGUAGE_DICTIONARIES = {
    "es": SPANISH_WORDS,
    "en": ENGLISH_WORDS,
    "fr": FRENCH_WORDS,
    "de": GERMAN_WORDS,
    "pt": PORTUGUESE_WORDS
}

def generate_passphrase(word_count: int = 4, language: str = "es", include_number: bool = True, separator: str = "-") -> Dict[str, Any]:
    """
    Genera una frase de contraseña (Passphrase) segura con soporte Multi-Idioma (es, en, fr, de, pt).
    """
    lang_key = language.lower()
    word_list = LANGUAGE_DICTIONARIES.get(lang_key, SPANISH_WORDS)
    
    selected_words = [secrets.choice(word_list) for _ in range(word_count)]
    
    if include_number:
        num = secrets.randbelow(90) + 10
        selected_words.append(str(num))

    passphrase = separator.join(selected_words)
    length = len(passphrase)
    
    pool_size = len(word_list)
    entropy = calculate_entropy(word_count, pool_size)
    rating = classify_entropy(entropy)

    return {
        "passphrase": passphrase,
        "word_count": word_count,
        "language": lang_key if lang_key in LANGUAGE_DICTIONARIES else "es (default)",
        "length": length,
        "entropy_bits": entropy,
        "rating": rating
    }
