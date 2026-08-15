from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from app.core.config import settings
from scripts.build_index import run_update_pipeline

scheduler = BackgroundScheduler()

def start_scheduler():
    """
    Inicia el programador de tareas en segundo plano.
    Utiliza los valores configurados en settings (día, hora, minuto).
    """
    scheduler.add_job(
        func=lambda: run_update_pipeline(force_download=True),
        trigger=CronTrigger(
            day=settings.CRON_UPDATE_DAY,
            hour=settings.CRON_UPDATE_HOUR,
            minute=settings.CRON_UPDATE_MINUTE
        ),
        id="monthly_dictionary_update",
        name="Actualizar diccionario de contraseñas programado",
        replace_existing=True
    )
    scheduler.start()
