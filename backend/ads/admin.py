from django.contrib import admin
from .models import AdJob

@admin.register(AdJob)
class AdJobAdmin(admin.ModelAdmin):
    list_display = ['product_name', 'target_platform', 'target_culture', 'status', 'progress_percentage', 'created_at', 'user']
    list_filter = ['status', 'target_platform', 'target_culture', 'created_at']
    search_fields = ['product_name', 'product_description', 'user__username']
    readonly_fields = ['id', 'created_at', 'updated_at', 'completed_at', 'video_file_path', 'script_json']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'product_name', 'product_description', 'target_platform', 'target_culture')
        }),
        ('Status', {
            'fields': ('status', 'progress_percentage', 'error_message')
        }),
        ('Generated Content', {
            'fields': ('script_json', 'video_file_path'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return self.readonly_fields + ['user']
        return self.readonly_fields
