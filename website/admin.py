from django.contrib import admin

from .models import Profile, Todo

admin.site.register(Todo)
admin.site.register(Profile)
