// Base URL of backend API
const API_BASE_URL = "/api";

function getCSRFToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]').value;
}

/**
 * Upload a document to backend
 */
function uploadDocument(forceUpload = false) {
    const fileInput = document.getElementById("fileInput");
    const file = fileInput.files[0];

    if (!file) {
        alert("Please select a file to upload");
        return;
    }

    const reader = new FileReader();

    reader.onload = function () {
        const base64Data = reader.result.split(",")[1];

        const payload = {
            file_name: file.name,
            file_type: file.type,
            content_base64: base64Data,
            force_upload: forceUpload   // 👈 NEW FIELD
        };

        fetch(`${API_BASE_URL}/documents/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCSRFToken()
            },
            body: JSON.stringify(payload)
        })
        .then(async response => {
    let data = {};
    try {
        data = await response.json();
    } catch (e) {}

    // ✅ HANDLE DUPLICATE FIRST
    if (response.status === 409 && data.duplicate) {
        const userConfirmed = confirm(
            "This document already exists. Do you want to upload again?"
        );

        if (userConfirmed) {
            uploadDocument(true);
        }
        return; // ⛔ STOP HERE
    }

    // ❌ HANDLE REAL ERRORS AFTER
    if (!response.ok) {
        throw new Error("Upload failed");
    }

    // ✅ SUCCESS
    loadDocuments();
    document.getElementById("fileInput").value = "";
})
        .catch(error => {
            console.error(error);
            alert("Error uploading document");
        });
    };

    reader.readAsDataURL(file);
}


/**
 * Fetch and display all uploaded documents
 */
function loadDocuments() {
    fetch(`${API_BASE_URL}/documents/`)
        .then(response => response.json())
        .then(data => {
            const list = document.getElementById("documentList");
            list.innerHTML = "";

            if (data.length === 0) {
                list.innerHTML = "<p>No documents uploaded</p>";
                return;
            }

            data.forEach(doc => {
            const row = document.createElement("div");
            row.style.display = "flex";
            row.style.justifyContent = "space-between";
            row.style.marginBottom = "8px";

            const name = document.createElement("span");
            name.textContent = doc.file_name;
            name.style.cursor = "pointer";
            name.onclick = () => previewDocument(doc.id);

            const delBtn = document.createElement("button");
            delBtn.textContent = "Delete";
            delBtn.style.marginLeft = "10px";
            delBtn.onclick = () => deleteDocument(doc.id);

            row.appendChild(name);
            row.appendChild(delBtn);
            list.appendChild(row);
        });

        })
        .catch(error => {
            console.error(error);
        });
}

/**
 * Fetch and preview a selected document
 */
function previewDocument(documentId) {
    fetch(`${API_BASE_URL}/documents/${documentId}/`)
        .then(response => {
            if (!response.ok) {
                throw new Error("Document not found");
            }
            return response.json();
        })
        .then(doc => {
            const previewArea = document.getElementById("previewArea");

            // PDF Preview
            if (doc.file_type.includes("pdf")) {
                previewArea.innerHTML = `
                    <embed 
                        src="data:application/pdf;base64,${doc.content_base64}"
                        type="application/pdf"
                        width="100%"
                        height="500px"
                    />
                `;
            }
            // Image Preview
            else if (doc.file_type.includes("image")) {
                previewArea.innerHTML = `
                    <img 
                        src="data:${doc.file_type};base64,${doc.content_base64}"
                        style="max-width: 100%; max-height: 500px;"
                    />
                `;
            }
            // Unsupported file type
            else {
                previewArea.innerHTML = `
                    <p>Preview not supported for this file type.</p>
                    <a download="${doc.file_name}" 
                       href="data:${doc.file_type};base64,${doc.content_base64}">
                       Download File
                    </a>
                `;
            }
        })
        .catch(error => {
            console.error(error);
            alert("Error loading document preview");
        });
}

function deleteDocument(documentId) {
    if (!confirm("Are you sure you want to delete this document?")) {
        return;
    }

    fetch(`/api/documents/${documentId}/`, {
        method: "DELETE",
        headers: {
        "X-CSRFToken": getCSRFToken()
    }
    })
    .then(response => {
        if (!response.ok) {
            throw new Error("Delete failed");
        }

        // Clear preview
        document.getElementById("previewArea").innerHTML = "Select a document";

        loadDocuments(); // refresh list
    })
    .catch(error => {
        console.error(error);
        alert("Error deleting document");
    });
}

function checkIfAdmin() {
    fetch("/api/admin/user-documents/")
        .then(res => {
            if (res.status === 200) {
                loadAdminDashboard();
            } else {
                loadDocuments(); // normal user flow
            }
        });
}
function loadAdminDashboard() {
    fetch("/api/admin/user-documents/")
        .then(response => response.json())
        .then(data => {
            const list = document.getElementById("documentList");
            list.innerHTML = "<h3>Admin View - Users</h3>";

            data.forEach(userBlock => {
                const userDiv = document.createElement("div");
                userDiv.style.border = "1px solid #aaa";
                userDiv.style.margin = "10px";
                userDiv.style.padding = "10px";

                const userTitle = document.createElement("h4");
                userTitle.textContent = userBlock.user;
                userDiv.appendChild(userTitle);

                userBlock.documents.forEach(doc => {
                    const docItem = document.createElement("div");
                    docItem.textContent = doc.file_name;
                    docItem.style.cursor = "pointer";
                    docItem.style.marginLeft = "20px";
                    docItem.onclick = () => previewDocument(doc.id);

                    userDiv.appendChild(docItem);
                });

                list.appendChild(userDiv);
            });
        });
}
function logout() {
    fetch('/api/logout/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCSRFToken()
        }
    }).then(() => {
        window.location.href = "/login";
    });
}

/**
 * Load documents when page loads
 */
document.addEventListener("DOMContentLoaded", checkIfAdmin);


