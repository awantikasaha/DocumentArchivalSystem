from django.urls import path
from .views import documentsapi, preview_document, index,signup, user_login, user_logout,admin_user_documents, login_page, signup_page

urlpatterns = [
    path('', index),  # UI
    path('login/', login_page),
    path('signup/', signup_page),
    path('api/signup/', signup),  # POST
    path('api/login/', user_login),  # POST
    path('api/logout/', user_logout),  # POST
    path('api/admin/user-documents/', admin_user_documents),  # GET
    path('api/documents/', documentsapi),  # GET + POST
    path('api/documents/<int:document_id>/', preview_document),  # GET + DELETE
]
