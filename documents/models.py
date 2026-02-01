from django.db import models
from django.contrib.auth.models import User

# Create your models here.
class Document(models.Model):
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=50)
    content_base64 = models.TextField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    owner=models.ForeignKey(User, on_delete=models.CASCADE,null=True,blank=True)

    def __str__(self):
        return self.title