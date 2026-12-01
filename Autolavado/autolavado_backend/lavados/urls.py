"""
Definición de rutas del módulo 'lavados' (parte del Front Controller bajo /api/).
"""
from django.urls import path
from . import views

urlpatterns = [
    path('catalogo/', views.catalogo_list_view, name='catalogo-list'),
    path('catalogo/<int:pk>/', views.catalogo_detail_view, name='catalogo-detail'),
    path('recomendar/', views.recomendar_y_crear_orden_view, name='recomendar-crear-orden'),
    path('ordenes/', views.ordenes_recientes_view, name='ordenes-list'),
    path('ordenes/<str:folio>/', views.orden_por_folio_view, name='orden-detail-folio'),
    path('asistente/', views.asistente_chat_view, name='asistente-chat'),
]

