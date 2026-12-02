from django.urls import path

from studio import views as v
from studio.bootstrap import first_admin

urlpatterns = [
    path("first-admin/", first_admin, name="first-admin"),
    path("", v.workspace, name="studio"),
    path("login/", v.sign_in, name="login"),
    path("logout/", v.sign_out, name="logout"),
    path("generate/", v.generate, name="generate"),
    path("jobs/<uuid:pk>/", v.job_state, name="job-state"),
    path("jobs/<uuid:pk>/delete/", v.delete_job, name="delete-job"),
    path("media/<uuid:pk>/<str:kind>/", v.media, name="media"),
    path("history/", v.history, name="history"),
    path("prompts/", v.library, name="library"),
    path("prompts/new/", v.edit_prompt, name="new-prompt"),
    path("prompts/<int:pk>/", v.edit_prompt, name="edit-prompt"),
    path("prompts/<int:pk>/delete/", v.delete_prompt, name="delete-prompt"),
    path("settings/", v.account_settings, name="settings"),
    path("admin/", v.admin_panel, name="admin-panel"),
    path("admin/users/new/", v.edit_user, name="new-user"),
    path("admin/users/<int:pk>/", v.edit_user, name="edit-user"),
    path("admin/users/<int:pk>/delete/", v.delete_user, name="delete-user"),
]
