from django.urls import path

from . import media, users, views

urlpatterns = [
    path("login/", views.AdminLoginView.as_view(), name="adminpanel_login"),
    path("logout/", views.admin_logout, name="adminpanel_logout"),
    path("", views.dashboard, name="adminpanel_dashboard"),
    path("account/password/", views.account_password, name="adminpanel_password"),
    path("users/", users.user_list, name="adminpanel_users"),
    path("users/add/", users.user_add, name="adminpanel_user_add"),
    path("users/<int:pk>/change/", users.user_change, name="adminpanel_user_change"),
    path("users/<int:pk>/delete/", users.user_delete, name="adminpanel_user_delete"),
    path("media/", media.library, name="adminpanel_media"),
    path("media/upload/", media.upload, name="adminpanel_media_upload"),
    path("media/delete/", media.delete, name="adminpanel_media_delete"),
    path("pages/<int:pk>/reorder-sections/", views.page_reorder_sections, name="adminpanel_reorder_sections"),
    path("messages/export/", views.enquiries_export, name="adminpanel_enquiries_export"),
    path("messages/<int:pk>/toggle-read/", views.contact_mark_read, name="adminpanel_contact_toggle_read"),
    path("pages/<int:pk>/create-draft/", views.page_create_draft, name="adminpanel_create_draft"),
    path("pages/<int:pk>/publish/", views.page_publish_draft, name="adminpanel_publish_draft"),
    path("versions/<int:pk>/restore/", views.revision_restore, name="adminpanel_restore"),
    path("versions/<int:pk>/as-draft/", views.revision_to_draft, name="adminpanel_version_draft"),
    path("<slug:resource>/", views.resource_list, name="adminpanel_list"),
    path("<slug:resource>/add/", views.resource_create, name="adminpanel_add"),
    path("<slug:resource>/bulk/", views.resource_bulk, name="adminpanel_bulk"),
    path("<slug:resource>/reorder/", views.resource_reorder, name="adminpanel_reorder"),
    path("<slug:resource>/<int:pk>/change/", views.resource_change, name="adminpanel_change"),
    path("<slug:resource>/<int:pk>/delete/", views.resource_delete, name="adminpanel_delete"),
]
