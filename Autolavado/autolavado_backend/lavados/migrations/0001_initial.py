from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='PaqueteServicio',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(db_index=True, max_length=50, unique=True)),
                ('nombre', models.CharField(max_length=120)),
                ('descripcion', models.TextField()),
                ('precio', models.DecimalField(decimal_places=2, max_digits=8)),
                ('duracion_minutos', models.PositiveIntegerField()),
                ('incluye_interior', models.BooleanField(default=False)),
                ('incluye_encerado', models.BooleanField(default=False)),
            ],
            options={
                'verbose_name': 'Paquete de Servicio',
                'verbose_name_plural': 'Paquetes de Servicio',
                'ordering': ['precio'],
            },
        ),
        migrations.CreateModel(
            name='OrdenLavado',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('folio', models.CharField(db_index=True, max_length=20, unique=True)),
                ('nombre_cliente', models.CharField(max_length=150)),
                ('placas', models.CharField(max_length=30)),
                ('tamano_vehiculo', models.PositiveSmallIntegerField(choices=[(1, 'Compacto'), (2, 'Sedán'), (3, 'SUV'), (4, 'Pickup / Van')])),
                ('nivel_suciedad', models.PositiveSmallIntegerField()),
                ('dias_sin_lavar', models.PositiveIntegerField()),
                ('tiene_pelo_mascota', models.BooleanField(default=False)),
                ('tiempo_disponible_min', models.PositiveIntegerField()),
                ('paquete_predicho_modelo', models.CharField(max_length=50)),
                ('paquete_final_recomendado', models.CharField(max_length=50)),
                ('confianza', models.FloatField()),
                ('corregido_por_reglas', models.BooleanField(default=False)),
                ('explicacion_regla', models.TextField(blank=True, default='')),
                ('ranking_alternativas', models.JSONField(default=list)),
                ('creado_en', models.DateTimeField(auto_now_add=True)),
                ('paquete_servicio', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='ordenes', to='lavados.paqueteservicio')),
            ],
            options={
                'verbose_name': 'Orden de Lavado',
                'verbose_name_plural': 'Órdenes de Lavado',
                'ordering': ['-creado_en'],
            },
        ),
    ]

