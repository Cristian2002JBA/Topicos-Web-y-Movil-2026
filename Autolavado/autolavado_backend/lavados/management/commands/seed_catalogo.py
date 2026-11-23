from django.core.management.base import BaseCommand
from lavados.seed import ejecutar_seed


class Command(BaseCommand):
    help = 'Pobla los 4 paquetes iniciales del catálogo de autolavado y órdenes de ejemplo.'

    def handle(self, *args, **options):
        ejecutar_seed()
        self.stdout.write(self.style.SUCCESS('Catálogo y órdenes de ejemplo poblados correctamente.'))

