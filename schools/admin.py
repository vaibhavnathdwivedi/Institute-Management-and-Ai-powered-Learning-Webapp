from django.contrib import admin
from schools.models import *

class AccountAffiliationAdmin(admin.ModelAdmin):
    list_display = ('school', 'account', 'registered_at')
    list_filter = ('school', 'registered_at')

class EventAdmin(admin.ModelAdmin):
    list_display = ('eventName', 'school', 'date')
    list_filter = ('school', 'date')

class FeeStatusAdmin(admin.ModelAdmin):
    list_display = ('student', 'school', 'due_date', 'status', 'fee_amount', 'payment_date')
    list_filter = ('status', 'due_date')
    list_editable = ('status', 'fee_amount')
    search_fields = ('student__username', 'student__email')

class ClassAssessmentAdmin(admin.ModelAdmin):
    list_display = ('account', 'school', 'standard', 'section', 'get_teachers', 'role')
    list_filter = ('school', 'standard', 'section', 'role')
    search_fields = ('account__username', 'account__email', 'teachers__username', 'teachers__email')
    filter_horizontal = ('teachers',)  # Adds a nice filter interface for the many-to-many field
    raw_id_fields = ('account', 'teacher')  # For better performance with large user bases
    
    def get_teachers(self, obj):
        return ", ".join([t.email for t in obj.teachers.all()])
    get_teachers.short_description = 'Teachers'

admin.site.register(RegisteredSchool)
admin.site.register(AccountAffiliation, AccountAffiliationAdmin)
admin.site.register(ClassAssessment, ClassAssessmentAdmin)
admin.site.register(Attendance)
admin.site.register(Event, EventAdmin)
admin.site.register(FeeStatus, FeeStatusAdmin)
