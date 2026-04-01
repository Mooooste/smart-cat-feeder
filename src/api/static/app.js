/* Smart Cat Feeder — Minimal vanilla JS */

// File upload preview
document.addEventListener("DOMContentLoaded", function () {
    const input = document.getElementById("photoInput");
    const preview = document.getElementById("preview");
    const dropZone = document.getElementById("dropZone");

    if (input && preview) {
        input.addEventListener("change", function () {
            preview.innerHTML = "";
            Array.from(this.files).forEach(function (file) {
                if (!file.type.startsWith("image/")) return;
                const img = document.createElement("img");
                img.src = URL.createObjectURL(file);
                preview.appendChild(img);
            });
        });
    }

    if (dropZone) {
        dropZone.addEventListener("dragover", function (e) {
            e.preventDefault();
            dropZone.classList.add("drag-over");
        });
        dropZone.addEventListener("dragleave", function () {
            dropZone.classList.remove("drag-over");
        });
        dropZone.addEventListener("drop", function (e) {
            e.preventDefault();
            dropZone.classList.remove("drag-over");
            if (input && e.dataTransfer.files.length) {
                input.files = e.dataTransfer.files;
                input.dispatchEvent(new Event("change"));
            }
        });
    }
});

// Manual dispense
function dispense(catName) {
    const toast = document.getElementById("toast");
    if (!toast) return;

    fetch("/feeding/dispense", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cat_name: catName }),
    })
        .then(function (r) { return r.json(); })
        .then(function (data) {
            toast.textContent = data.message;
            toast.classList.remove("hidden");
            setTimeout(function () {
                toast.classList.add("hidden");
            }, 3000);
            if (data.ok) {
                setTimeout(function () { location.reload(); }, 1500);
            }
        })
        .catch(function () {
            toast.textContent = "Network error.";
            toast.classList.remove("hidden");
            setTimeout(function () { toast.classList.add("hidden"); }, 3000);
        });
}
