from django.shortcuts import render, get_object_or_404,redirect
from django.views.decorators.csrf import csrf_exempt

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from .models import Document
from .serializers import DocumentSerializer, DocumentListSerializer

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from django.contrib.auth import authenticate, login, logout

# =========================
# UI VIEW
# =========================
def index(request):
    if not request.user.is_authenticated:
        return redirect('/login')
    return render(request, 'documents/index.html')


def login_page(request):
    return render(request, 'documents/login.html')

def signup_page(request):
    return render(request, 'documents/signup.html')

@csrf_exempt
@api_view(['POST'])
def signup(request):
    email=  request.data.get('email')
    password=  request.data.get('password')

    if User.objects.filter(username=email).exists():
        return Response({"error": "User with this email already exists."}, 
        status=status.HTTP_400_BAD_REQUEST)

    try:
        validate_password(password)
    except ValidationError as e:
        return Response({"error": e.messages}, status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.create_user(username=email, email=email, password=password)
    return Response({"message": "User created successfully."}, status=status.HTTP_201_CREATED)    

@csrf_exempt
@api_view(['POST'])
def user_login(request):
    email = request.data.get('email')
    password = request.data.get('password')

    user = authenticate(username=email, password=password)

    if user is not None:
        login(request, user)
        return Response(
            {"message": "Login successful"},
            status=status.HTTP_200_OK
        )
    else:
        return Response(
            {"error": "Invalid credentials"},
            status=status.HTTP_401_UNAUTHORIZED
        )

# =========================
# LIST + UPLOAD DOCUMENTS
# =========================
@api_view(['GET', 'POST'])
def documentsapi(request):
    if not request.user.is_authenticated:
        return Response(
            {"error": "Login required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    """
    GET  -> List all documents (metadata only)
    POST -> Upload document with duplicate detection
    """

    # ---------- LIST DOCUMENTS ----------
    if request.method == 'GET':
        documents = Document.objects.filter(owner=request.user).order_by('-uploaded_at')
        serializer = DocumentListSerializer(documents, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # ---------- UPLOAD DOCUMENT ----------
    if request.method == 'POST':
        file_name = request.data.get('file_name')
        file_type = request.data.get('file_type')
        force_upload = request.data.get('force_upload', False)

        # Check if duplicate exists
        duplicate_exists = Document.objects.filter(
            file_name=file_name,
            file_type=file_type,
            owner=request.user
        ).exists()

        # Duplicate found and user has NOT confirmed
        if duplicate_exists and not force_upload:
            return Response(
                {
                    "duplicate": True,
                    "message": "Document with same name and type already exists"
                },
                status=status.HTTP_409_CONFLICT
            )

        # Save document
        if duplicate_exists and force_upload:
            # Split name and extension
            name, ext = file_name.rsplit('.', 1)

            # Find existing versions
            existing_files = Document.objects.filter(
                file_name__startswith=name,
                file_type=file_type,
                owner=request.user
            ).values_list('file_name', flat=True)

            # Determine next version number
            version = 1
            new_file_name = f"{name}_{version}.{ext}"

            while new_file_name in existing_files:
                version += 1
                new_file_name = f"{name}_{version}.{ext}"

            # Replace file name in request data
            request.data['file_name'] = new_file_name

        serializer = DocumentSerializer(data=request.data)
        if serializer.is_valid():
            document = serializer.save(owner=request.user)

            return Response(
                {
                    "id": document.id,
                    "file_name": document.file_name,
                    "file_type": document.file_type,
                    "uploaded_at": document.uploaded_at,
                },
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# =========================
# PREVIEW + DELETE DOCUMENT
# =========================
@api_view(['GET', 'DELETE'])
def preview_document(request, document_id):
    """
    GET    -> Preview a single document (Base64)
    DELETE -> Delete a document
    """
    if not request.user.is_authenticated:
        return Response(
            {"error": "Login required"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    document = get_object_or_404(Document, id=document_id)
    if not request.user.is_staff and document.owner != request.user:
        return Response(
            {"error": "You are not allowed to access this document"},
            status=status.HTTP_403_FORBIDDEN
        )
    # ---------- PREVIEW ----------
    if request.method == 'GET':
        serializer = DocumentSerializer(document)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # ---------- DELETE ----------
    if request.method == 'DELETE':
        document.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

@api_view(['GET'])
def admin_user_documents(request):
    if not request.user.is_authenticated:
        return Response(
            {"error": "Login required"})
    if not request.user.is_staff:
        return Response(
            {"error": "Admin access required"},
            status=status.HTTP_403_FORBIDDEN
        )
    users= User.objects.all()
    result=[]            
    for user in users:
        docs = Document.objects.filter(owner=user)
        serializer = DocumentListSerializer(docs, many=True)
        result.append({
            "user": user.username,
            "documents": serializer.data
        })
    return Response(result, status=status.HTTP_200_OK)

@api_view(['POST'])
def user_logout(request):
    logout(request)
    return Response({"message": "Logged out successfully"})