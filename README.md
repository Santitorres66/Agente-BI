# Agente BI

Copiloto de **Business Intelligence** que traduce preguntas en **lenguaje natural** a
consultas **DAX**, las ejecuta contra un modelo semántico de **Power BI** (vía XMLA/ADOMD)
y devuelve los resultados formateados.

- 🧠 Un LLM (modelos Llama servidos por **Groq**) genera el DAX.
- 🧭 Un **router** clasifica cada pregunta hacia el modelo correcto (**Ventas** o **Stock/Inventario**).
- 🔌 La consulta se ejecuta en Power BI mediante **ADOMD.NET** y se muestra formateada.
- 💬 Con memoria conversacional (entiende seguimientos como *"¿y en mayo?"*).

Dos interfaces sobre el mismo núcleo:

| Interfaz | Archivo | Descripción |
|----------|---------|-------------|
| **Web**  | `app_web.py` | UI en Streamlit, tema oscuro esmeralda, historial de conversaciones. |
| **CLI**  | `app.py`     | Copiloto de consola, mismo motor. |

---

## Arquitectura

```
config/    → carga de variables de entorno (.env) y configuración tipada
prompts/   → system prompts de DAX como archivos de texto (uno por modelo)
utils/     → helpers puros: extracción de DAX, formateo de DataFrames
services/  → adaptadores externos: LLMClient (Groq) y PowerBIClient (ADOMD)
core/      → lógica del copiloto: registry, router y el orquestador Copilot
app.py     → entrypoint CLI (delgado)
app_web.py → entrypoint web / Streamlit (delgado)
```

Regla de dependencias: `app_* → core → services → config/utils`. El núcleo no conoce
Streamlit ni la consola, así que la lógica se testea y reutiliza sin la UI.

---

## Requisitos

- **Python 3.10+**
- **Windows** (el driver ADOMD es de Microsoft).
- **Driver ADOMD.NET de Microsoft** — parte de las *SQL Server Analysis Services client libraries*
  ([descarga oficial](https://learn.microsoft.com/analysis-services/client-libraries)).
  Debe quedar en la ruta indicada por `ADOMD_PATH` (por defecto
  `C:\Program Files\Microsoft.NET\ADOMD.NET\160`).
- Una **API key de Groq** ([console.groq.com/keys](https://console.groq.com/keys)).
- Un **workspace de Power BI** con endpoint XMLA habilitado (Premium / PPU).

> Sin el driver ADOMD la app **igual levanta**, pero las consultas reales a Power BI fallarán
> con un error claro.

---

## Instalación

```bash
# 1. (Opcional) entorno virtual
python -m venv .venv
.venv\Scripts\activate

# 2. Dependencias
pip install -r requirements.txt

# 3. Configuración
copy .env.example .env
#   → editá .env y completá al menos GROQ_API_KEY y XMLA_SERVER
```

### Configuración del `.env`

| Variable | Descripción |
|----------|-------------|
| `GROQ_API_KEY` | **Obligatoria.** API key de Groq. |
| `GROQ_MODEL` | Modelo para generar el DAX (por defecto `llama-3.3-70b-versatile`). |
| `GROQ_ROUTER_MODEL` | Modelo del router. |
| `XMLA_SERVER` | URL XMLA de tu workspace de Power BI. |
| `PBI_CATALOG` | Nombre del modelo semántico (dataset) por defecto. |
| `ADOMD_PATH` | Ruta local al driver ADOMD.NET. |
| `PBI_USER` / `PBI_PASSWORD` | Credenciales opcionales (solo el CLI las usa; si están vacías, las pide). |

> 🔒 **Seguridad:** `.env` está en `.gitignore` y **no debe commitearse nunca**. Contiene tus secretos.

---

## Uso

### Web (recomendado)

```bash
python -m streamlit run app_web.py
```

Abrí <http://localhost:8501>, cargá las credenciales de Power BI en la barra lateral y consultá.

### CLI

```bash
python app.py
```

Escribí tu pregunta; `limpiar` reinicia el contexto y `salir` cierra.

---

## Estructura del proyecto

```
mini_copilot_bi1/
├── app.py                    # entrypoint CLI
├── app_web.py                # entrypoint web (Streamlit)
├── requirements.txt
├── .env.example              # plantilla de configuración
├── config/
│   └── settings.py
├── prompts/
│   ├── router.txt
│   ├── ventas.txt
│   └── stock_inventario.txt
├── services/
│   ├── llm_client.py
│   └── powerbi_client.py
├── core/
│   ├── models.py
│   ├── registry.py
│   ├── router.py
│   └── copilot.py
└── utils/
    ├── dax.py
    └── formatting.py
```

## Extender con un nuevo modelo semántico

1. Agregá el system prompt en `prompts/<nombre>.txt`.
2. Registrá el modelo en `core/registry.py` (`SemanticModel` con su `prompt_file` y `fallback_dax`).

El router lo tendrá en cuenta automáticamente.
