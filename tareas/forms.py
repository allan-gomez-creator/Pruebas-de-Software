"""
tareas/forms.py — FORMULARIO Y VALIDACIÓN DE TAREAS (Sprint 3).

Define `TareaForm`, un ModelForm vinculado al modelo `Tarea` que valida
campos obligatorios, formato de fechas, estados permitidos y coherencia
del rango de fechas en el servidor.
"""

from django import forms

from .models import Tarea

# Mensaje genérico reutilizable para campos obligatorios.
MSG_OBLIGATORIO = 'Este campo es obligatorio.'


class TareaForm(forms.ModelForm):
    """Formulario para crear y editar una tarea (CA-01, CA-02, CA-05, CA-10, CA-11)."""

    class Meta:
        model = Tarea
        # El campo `usuario` se excluye a propósito: siempre se asigna en la vista desde `request.user`.
        fields = ['nombre', 'descripcion', 'fecha_inicio', 'fecha_fin', 'estado']
        # Widgets HTML5: los campos de fecha usan selector nativo (`type="date"`) en formato ISO.
        widgets = {
            'nombre': forms.TextInput(attrs={'placeholder': 'Ej. Entregar informe'}),
            'descripcion': forms.Textarea(attrs={'rows': 4}),
            'fecha_inicio': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'fecha_fin': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }
        # Mensajes de error personalizados en español para cada regla de validación.
        error_messages = {
            'nombre': {'required': 'El nombre es obligatorio.'},
            'fecha_inicio': {'required': 'La fecha de inicio es obligatoria.',
                             'invalid': 'Ingresa una fecha de inicio válida.'},
            'fecha_fin': {'required': 'La fecha de fin es obligatoria.',
                          'invalid': 'Ingresa una fecha de fin válida.'},
            'estado': {'required': 'Selecciona un estado.',
                       'invalid_choice': 'Estado no permitido: elige Pendiente, En progreso o Completada.'},
        }

    def clean(self):
        """Valida reglas entre campos: fecha de fin >= fecha de inicio (CA-02 y CA-11)."""
        cleaned = super().clean()
        inicio = cleaned.get('fecha_inicio')
        fin = cleaned.get('fecha_fin')
        # Solo compara si ambas fechas superaron la validación individual de formato.
        if inicio and fin and fin < inicio:
            self.add_error('fecha_fin', 'La fecha de fin no puede ser anterior a la fecha de inicio.')
        return cleaned