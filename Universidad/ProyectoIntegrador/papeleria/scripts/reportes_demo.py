"""Crea 6 reportes [DEMO] sin alertas ni Telegram. Uso: docker compose exec -T backend gosu vigia python manage.py shell -c "$(cat reportes_demo.py)"."""
# Correr con `gosu vigia`: como root, las carpetas nuevas de fotos dejan a la app sin permiso de escritura.
import os
assert os.getuid() != 0, "usar gosu vigia"
import io
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.db import transaction
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from apps.alertas.models import Alerta
from apps.notificaciones.models import Notificacion
from apps.reportes import fotos
from apps.reportes.models import ReporteCiudadano as R
from apps.satelital.geografia import esta_en_colombia
from apps.usuarios.models import Municipio, Usuario

MARCA = "[DEMO] "
def dibujo(i):
    cielo = [(168,205,230),(244,196,140),(190,210,215),(150,180,205),(235,210,170),(175,200,220)][i]
    im = Image.new("RGB", (1200, 900), cielo)
    humo = Image.new("RGBA", im.size, (0,0,0,0)); h = ImageDraw.Draw(humo)
    x0 = 350 + i*90
    for k in range(14):
        r = 35 + k*11; x = x0 + k*k*1.6; y = 560 - k*38
        h.ellipse((x-r, y-r, x+r, y+r), fill=(95,95,100,max(40,190-k*11)))
    humo = humo.filter(ImageFilter.GaussianBlur(16))
    d = ImageDraw.Draw(im)
    d.polygon([(0,620),(250,480),(520,580),(800,460),(1200,600),(1200,900),(0,900)], fill=(62,104,66))
    d.polygon([(0,730),(400,640),(760,720),(1200,650),(1200,900),(0,900)], fill=(38,76,46))
    im.paste(humo, (0,0), humo)
    for k in range(5):
        x = x0-60+k*28; a = 45+(k*37+i*13)%40
        d.polygon([(x-18,600),(x,600-a),(x+18,600)], fill=(226,98,28)); d.polygon([(x-9,600),(x,600-a//2),(x+9,600)], fill=(255,205,70))
    d.rectangle((0,800,1200,900), fill=(4,83,43))
    d.text((600,850), "IMAGEN DE PRUEBA · NO ES UN INCENDIO REAL", fill="white", font=ImageFont.load_default(38), anchor="mm")
    b = io.BytesIO(); im.save(b, "JPEG", quality=88); b.seek(0); return b

# (lugar, lon, lat del incendio, lon, lat del ciudadano, texto, estado)
L = [("Rionegro", -75.4100, 6.1300, -75.4040, 6.1350, "Columna de humo en una ladera, visible desde la vía.", "pendiente"),
     ("Guarne", -75.4200, 6.2700, -75.4290, 6.2760, "Quema de rastrojo que se está extendiendo hacia el bosque.", "pendiente"),
     ("El Carmen de Viboral", -75.2900, 6.0500, -75.3000, 6.0560, "Fuego en un potrero cerca de una quebrada.", "pendiente"),
     ("Marinilla", -75.3000, 6.1900, -75.3100, 6.1850, "Humo persistente desde la mañana en zona de cultivos.", "validado"),
     ("La Ceja", -75.4300, 5.9900, -75.4240, 5.9960, "Llamas en pastizal, sin viviendas cerca.", "validado"),
     ("El Retiro", -75.5000, 6.0200, -75.4950, 6.0260, "Humo cerca de una finca.", "rechazado")]
ciu = Usuario.objects.get(username="prueba_ciudadano"); adm = Usuario.objects.get(username="prueba_admin")
assert not R.objects.filter(descripcion__startswith=MARCA).exists(), "ya existen"
antes = (Alerta.objects.exclude(tipo_disparador="deteccion_satelital").count(), R.objects.count())
for m, x, y, *_ in L:
    p = Point(x, y, srid=4326); mun = Municipio.objects.filter(geom__contains=p).first()
    assert esta_en_colombia(x, y); print(m, "->", mun)
with transaction.atomic():
    for i, (m, x, y, ux, uy, t, est) in enumerate(L):
        foto, mini, _ = fotos.procesar(dibujo(i))
        # Sin MotorAlertas a propósito: no crea alertas ni envía Telegram.
        r = R.objects.create(ciudadano=ciu, foto=foto, miniatura=mini, descripcion=f"{MARCA}{t}",
            ubicacion_incendio=Point(x, y, srid=4326), ubicacion_usuario=Point(ux, uy, srid=4326))
        if est == "validado": r.validar(adm)
        elif est == "rechazado": r.rechazar(adm)
        print(r.pk, m, r.estado, round(r.distancia_reportada(), 2), "km")
despues = (Alerta.objects.exclude(tipo_disparador="deteccion_satelital").count(), R.objects.count())
print("alertas/reportes antes y después:", antes, despues)
