"""Borra los reportes [DEMO] de prueba_ciudadano, sus fotos y las alertas que solo dependen de ellos."""
# Correr con `gosu vigia`: como root, las carpetas nuevas de fotos dejan a la app sin permiso de escritura.
import os
assert os.getuid() != 0, "usar gosu vigia"
from django.db import transaction
from apps.alertas.models import Alerta, AlertaReporte
from apps.reportes.models import ReporteCiudadano as R
demo = R.objects.filter(descripcion__startswith="[DEMO] ", ciudadano__username="prueba_ciudadano")
ids = list(demo.values_list("pk", flat=True))
archivos = [(f.storage, f.name) for r in demo for f in (r.foto, r.miniatura) if f]
with transaction.atomic():
    al = list(Alerta.objects.filter(reportes__in=ids).exclude(reportes__in=R.objects.exclude(pk__in=ids)).values_list("pk", flat=True).distinct())
    Alerta.objects.filter(pk__in=al).delete()
    AlertaReporte.objects.filter(reporte__in=ids).delete()
    R.objects.filter(pk__in=ids).delete()
for st, n in archivos: st.delete(n)
print("reportes", len(ids), "alertas", len(al), "archivos", len(archivos), "quedan", R.objects.count())
