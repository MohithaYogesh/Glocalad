from django.contrib import admin
from .models import AdJob


@admin.register(AdJob)
class AdJobAdmin(admin.ModelAdmin):
    list_display = (
        'product_name',
        'target_platform',
        'target_culture',
        'status',
        'progress_percentage',
        'created_at',
        'user',
    )

    list_filter = (
        'status',
        'target_platform',
        'target_culture',
    )

    search_fields = (
        'product_name',
        'user__username',
    )

    readonly_fields = (
        'id',
        'created_at',
        'updated_at',
        'completed_at',
        'video_file_path',
        'script_json',
    )

    ordering = ('-created_at',)
    list_per_page = 25

    def get_readonly_fields(self, request, obj=None):
        return (
            self.readonly_fields + ('user',)
            if obj
            else self.readonly_fields
        )
