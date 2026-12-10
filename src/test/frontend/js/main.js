const API_BASE = "http://localhost:8000";

function getToken() {
    return localStorage.getItem("access_token");
}

function updateUI() {
    const hasToken = Boolean(getToken());
    document.getElementById("authSection").style.display = hasToken ? "none" : "block";
    document.getElementById("uploadSection").style.display = hasToken ? "block" : "none";
    if (hasToken) loadFiles();
}

async function register() {
    const username = document.getElementById("regUsername").value;
    const password = document.getElementById("regPassword").value;

    const res = await fetch(`${API_BASE}/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
    });
    if (!res.ok) return alert("Đăng ký thất bại");
    alert("Register is succes, let login!");
}

async function login() {
    const username = document.getElementById("loginUsername").value;
    const password = document.getElementById("loginPassword").value;
    
    const formData = new URLSearchParams({ username, password });
    
    const res = await fetch(`${API_BASE}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: formData,
        credentials: "include",
    });
    if (!res.ok) return alert("Wrong detail login");

    const data = await res.json();
    localStorage.setItem("access_token", data.access_token);
    updateUI();
}

async function logout() {
  const token = getToken();
  try {
    const res = await fetch(`${API_BASE}/logout`, {
      method: "POST",
      headers: {
        ...(token && { "Authorization": `Bearer ${token}` }),
        "Content-Type": "application/json"
      },
      credentials: "include",
    });

    if (!res.ok && res.status !== 401) {
      alert("Logout is inactive");
    }
  } catch (err) {
    console.error(err);
  } finally {
    localStorage.removeItem("access_token");
    document.getElementById("fileList").innerHTML = "";
    document.getElementById("viewer").src = "";
    updateUI();
  }
}

const originalFetch = window.fetch;
let refreshPromise = null;
async function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = originalFetch(`${API_BASE}/refresh`, {
      method: "POST",
      credentials: "include",
    })
      .then(async (res) => {
        if (!res.ok) throw new Error("Refresh failed");
        const data = await res.json();
        localStorage.setItem("access_token", data.access_token);
        return data.access_token;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

window.fetch = async (url, options = {}) => {
  const urlStr = url.toString();
  if (!urlStr.startsWith(API_BASE)) {
    return originalFetch(url, options);
  }

  const isSkipRefresh = ["/register","/login", "/refresh", "/logout"].some((path) =>
    urlStr.includes(path)
  );
  const token = getToken()
  let res = await originalFetch(url, {
    ...options,
    headers: {
      ...options.headers,
      ...(token && { Authorization: `Bearer ${token}` }),
    },
  });

  if (res.status === 401 && !isSkipRefresh) {
    try {
      const newToken = await refreshAccessToken();
      res = await originalFetch(url, {
        ...options,
        headers: {
          ...options.headers,
          Authorization: `Bearer ${newToken}`,
        },
      });
    } catch {
      localStorage.removeItem("access_token");
      updateUI();
      throw new Error("Session expired");
    }
  }

  return res;
};

async function uploadFile() {
    const file = document.getElementById("fileInput").files[0];
    if (!file) return;

    const presignRes = await fetch(`${API_BASE}/files/presign`, {
        method: "POST",
        headers: {
            "Authorization": `Bearer ${getToken()}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            filename: file.name,
            content_type: file.type,
            size_bytes: file.size
        })
    });
    if (presignRes.status === 401) return logout();
    if (!presignRes.ok) return;
    const { file_id, upload_url } = await presignRes.json();

    const s3Res = await fetch(upload_url, {
        method: "PUT",
        headers: { "Content-Type": file.type },
        body: file
    });
    if (!s3Res.ok) return;

    await fetch(`${API_BASE}/files/${file_id}/confirm`, {
        method: "POST",
        headers: { "Authorization": `Bearer ${getToken()}` }
    });

    loadFiles();
}

let currentPage = 1;
async function loadFiles(page = 1) {
    currentPage = page;
    const search = document.getElementById("searchInput")?.value.trim() || "";
    const params = new URLSearchParams({ page, limit: 2 });
    if (search) params.append("search", search);

    const res = await fetch(`${API_BASE}/files/?${params}`, {
        headers: { "Authorization": `Bearer ${getToken()}` }
    });
    if (res.status === 401) return logout();

    const data = await res.json();
    const listEl = document.getElementById("fileList");
    listEl.innerHTML = data.items
        .map(
            (file) => `
                <li>
                    ${file.name}
                    <button type="button" onclick="viewFile('${file.id}')">Xem</button>
                    <button type="button" onclick="renameFile('${file.id}', decodeURIComponent('${encodeURIComponent(file.name)}'))">Sửa</button>
                    <button type="button" onclick="deleteFile('${file.id}')">Xóa</button>
                </li>
            `
        )
        .join("");

    document.getElementById("page-info").textContent = `Trang ${data.page} / ${data.total_pages}`;
    const prevBtn = document.getElementById("prev-btn");
    const nextBtn = document.getElementById("next-btn");
    prevBtn.disabled = data.page <= 1;
    nextBtn.disabled = data.page >= data.total_pages;
    prevBtn.onclick = () => loadFiles(data.page - 1);
    nextBtn.onclick = () => loadFiles(data.page + 1);
}

async function renameFile(fileId, oldName) {
    const newName = prompt("Nhập tiêu đề mới:", oldName);
    if (!newName || !newName.trim() || newName.trim() === oldName) return;

    const res = await fetch(`${API_BASE}/files/${fileId}`, {
        method: "PATCH",
        headers: {
            "Authorization": `Bearer ${getToken()}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ name: newName.trim() })
    });
    if (res.status === 401) return logout();
    if (!res.ok) return alert("Sửa tiêu đề thất bại");

    loadFiles(currentPage);
}

async function viewFile(fileId) {
    const res = await fetch(`${API_BASE}/files/${fileId}/view`, {
        headers: { "Authorization": `Bearer ${getToken()}` }
    });
    if (res.status === 401) return logout();

    const data = await res.json();
    document.getElementById("viewer").src = data.url;
}

async function deleteFile(fileId) {
    if (!confirm("Bạn có chắc muốn xóa file này?")) return;

    const res = await fetch(`${API_BASE}/files/${fileId}`, {
        method: "DELETE",
        headers: { "Authorization": `Bearer ${getToken()}` }
    });
    if (res.status === 401) return logout();
    if (!res.ok) return alert("Xóa file thất bại");

    document.getElementById("viewer").src = "";
    const targetPage = document.querySelectorAll("#fileList li").length === 1 && currentPage > 1
        ? currentPage - 1
        : currentPage;
    loadFiles(targetPage);
}

updateUI();