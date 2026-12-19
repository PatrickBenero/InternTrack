from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import User

from accounts.models import ContactMessage, StudentProfile


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    extra = 0


class UserAdmin(DjangoUserAdmin):
    inlines = [StudentProfileInline]


admin.site.unregister(User)
admin.site.register(User, UserAdmin)
admin.site.register(ContactMessage)
