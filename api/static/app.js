document.addEventListener("DOMContentLoaded", () => {
    const fileInput = document.getElementById("fileInput");
    const dropzone = document.getElementById("dropzone");
    const dropzonePrompt = document.getElementById("dropzonePrompt");
    const previewBox = document.getElementById("previewBox");
    const imagePreview = document.getElementById("imagePreview");
    const changeBtn = document.getElementById("changeBtn");
    const clearBtn = document.getElementById("clearBtn");
    const identifyBtn = document.getElementById("identifyBtn");
    const btnSpinner = document.getElementById("btnSpinner");
    const thresholdSlider = document.getElementById("thresholdSlider");
    const thresholdVal = document.getElementById("thresholdVal");

    const idleState = document.getElementById("idleState");
    const resultsContainer = document.getElementById("resultsContainer");
    const statusBanner = document.getElementById("statusBanner");
    const statusBadge = document.getElementById("statusBadge");
    const inputFormatBadge = document.getElementById("inputFormatBadge");
    const plantTitle = document.getElementById("plantTitle");
    const confidenceSubtitle = document.getElementById("confidenceSubtitle");
    const confidenceLabel = document.getElementById("confidenceLabel");
    const confidenceCircle = document.getElementById("confidenceCircle");
    const candidatesBox = document.getElementById("candidatesBox");
    const confidenceNumber = document.getElementById("confidenceNumber");
    const latencyVal = document.getElementById("latencyVal");
    const appliedThreshold = document.getElementById("appliedThreshold");
    const candidatesList = document.getElementById("candidatesList");
    const uncertainBanner = document.getElementById("uncertainBanner");
    const uncertainMessage = document.getElementById("uncertainMessage");
    const ayurvedicCard = document.getElementById("ayurvedicCard");



    // Dataset Explorer elements
    const datasetClassSelect = document.getElementById("datasetClassSelect");
    const datasetImageChips = document.getElementById("datasetImageChips");

    // Ayurvedic Info fields
    const infoBotanical = document.getElementById("infoBotanical");
    const infoFamily = document.getElementById("infoFamily");
    const infoCommon = document.getElementById("infoCommon");
    const infoParts = document.getElementById("infoParts");
    const infoUses = document.getElementById("infoUses");
    const infoPreparation = document.getElementById("infoPreparation");
    const infoPrecautions = document.getElementById("infoPrecautions");
    const infoHowToUse = document.getElementById("infoHowToUse");
    const infoReferences = document.getElementById("infoReferences");
    const disclaimerText = document.getElementById("disclaimerText");

    let currentFile = null;
    let datasetImagesMap = {};

    // Threshold slider update
    thresholdSlider.addEventListener("input", (e) => {
        thresholdVal.textContent = `${e.target.value}%`;
    });

    // Reset file input value on click so selecting the same file triggers 'change'
    fileInput.addEventListener("click", () => {
        fileInput.value = "";
    });

    // File input change handler (fires when user picks any file via Browse or dialog)
    fileInput.addEventListener("change", (e) => {
        if (e.target.files && e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });

    const browseBtn = document.getElementById("browseBtn");
    if (browseBtn) {
        browseBtn.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            fileInput.click();
        });
    }

    // Dropzone click handler: opens file picker if not clicking action buttons
    dropzone.addEventListener("click", (e) => {
        // If clicking action buttons, let their handlers work
        if (e.target.closest("#browseBtn") || e.target.closest("#changeBtn") || e.target.closest("#clearBtn")) {
            return;
        }
        fileInput.click();
    });

    // Change image button click: open file picker directly
    if (changeBtn) {
        changeBtn.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            fileInput.click();
        });
    }

    // Clear image button click: reset to empty state
    if (clearBtn) {
        clearBtn.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            resetUploadState();
        });
    }

    // Clicking preview image directly opens file picker
    if (imagePreview) {
        imagePreview.addEventListener("click", (e) => {
            e.preventDefault();
            e.stopPropagation();
            fileInput.click();
        });
    }

    function resetUploadState() {
        currentFile = null;
        fileInput.value = "";
        previewBox.classList.add("hidden");
        dropzonePrompt.classList.remove("hidden");
        identifyBtn.disabled = true;
        idleState.classList.remove("hidden");
        resultsContainer.classList.add("hidden");
    }

    // Drag & Drop Handlers
    ["dragenter", "dragover"].forEach(evt => {
        dropzone.addEventListener(evt, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.add("dragover");
        });
    });

    ["dragleave", "drop"].forEach(evt => {
        dropzone.addEventListener(evt, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropzone.classList.remove("dragover");
        });
    });

    dropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove("dragover");
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });

    // Clipboard Paste Handler (Allow pasting screenshots / leaf photos directly!)
    window.addEventListener("paste", (e) => {
        const items = (e.clipboardData || e.originalEvent.clipboardData).items;
        for (let index in items) {
            const item = items[index];
            if (item.kind === 'file' && item.type.startsWith('image/')) {
                const blob = item.getAsFile();
                handleFileSelect(blob);
                break;
            }
        }
    });

    // Core File Selection & Preview Handler
    function handleFileSelect(file) {
        if (!file || !file.type.startsWith("image/")) {
            alert("Please select a valid image file (PNG, JPG, JPEG, WEBP).");
            return;
        }

        currentFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            dropzonePrompt.classList.add("hidden");
            previewBox.classList.remove("hidden");
            identifyBtn.disabled = false;

            // Automatically run identification immediately upon upload!
            runPrediction();
        };
        reader.readAsDataURL(file);
    }

    // Load full dataset list for the Explorer dropdown (if present)
    async function initDatasetExplorer() {
        if (!datasetClassSelect) return;
        try {
            const res = await fetch("/api/dataset-images");
            if (!res.ok) return;
            const data = await res.json();
            if (data.success && data.dataset_images) {
                datasetImagesMap = data.dataset_images;
                datasetClassSelect.innerHTML = '<option value="">-- Select Plant Class --</option>';
                data.classes.forEach(c => {
                    const opt = document.createElement("option");
                    opt.value = c;
                    opt.textContent = `${c} (${(datasetImagesMap[c] || []).length} PNG images)`;
                    datasetClassSelect.appendChild(opt);
                });

                // Auto-select first class as demo
                if (data.classes.length > 0) {
                    datasetClassSelect.value = "Neem";
                    updateDatasetImageChips("Neem");
                }
            }
        } catch (err) {
            console.warn("Failed to load dataset images map:", err);
        }
    }

    if (datasetClassSelect) {
        datasetClassSelect.addEventListener("change", (e) => {
            const cls = e.target.value;
            updateDatasetImageChips(cls);
        });
    }

    function updateDatasetImageChips(cls) {
        if (!datasetImageChips) return;
        datasetImageChips.innerHTML = "";
        if (!cls || !datasetImagesMap[cls]) return;

        datasetImagesMap[cls].forEach((filename, idx) => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "dataset-img-btn";
            btn.innerHTML = `<span>🖼️</span> ${filename}`;
            btn.title = `Test with ${cls}/${filename}`;
            btn.addEventListener("click", () => loadAndTestSample(cls, idx, filename));
            datasetImageChips.appendChild(btn);
        });
    }

    async function loadAndTestSample(className, imgIdx, filename) {
        try {
            const url = `/sample-image/${className}/${imgIdx}`;
            const res = await fetch(url);
            if (!res.ok) throw new Error("Could not fetch dataset image");
            const blob = await res.blob();
            const file = new File([blob], filename || `${className}_${imgIdx + 1}.png`, { type: "image/png" });
            handleFileSelect(file);
        } catch (err) {
            alert(`Error loading dataset image: ${err.message}`);
        }
    }

    async function loadAndTestUrl(url) {
        try {
            const res = await fetch(url);
            if (!res.ok) throw new Error("Could not fetch leaf specimen image");
            const blob = await res.blob();
            const filename = url.split("/").pop() || "specimen.png";
            const file = new File([blob], filename, { type: blob.type || "image/png" });
            handleFileSelect(file);
        } catch (err) {
            alert(`Error loading leaf image: ${err.message}`);
        }
    }

    // Quick Samples Click Handler
    document.querySelectorAll(".sample-chip").forEach(chip => {
        chip.addEventListener("click", async () => {
            const className = chip.getAttribute("data-class");
            const imgNum = chip.getAttribute("data-num");
            const imgUrl = chip.getAttribute("data-img-url");
            if (className) {
                loadAndTestSample(className, parseInt(imgNum, 10));
            } else if (imgUrl) {
                loadAndTestUrl(imgUrl);
            }
        });
    });

    // Manual Identify Button Click
    identifyBtn.addEventListener("click", runPrediction);

    async function runPrediction() {
        if (!currentFile) return;

        identifyBtn.disabled = true;
        btnSpinner.classList.remove("hidden");

        const formData = new FormData();
        formData.append("image", currentFile);
        const threshold = parseFloat(thresholdSlider.value) / 100.0;
        formData.append("threshold", threshold.toString());

        try {
            const res = await fetch("/api/predict", {
                method: "POST",
                body: formData
            });

            const data = await res.json();
            btnSpinner.classList.add("hidden");
            identifyBtn.disabled = false;

            if (!res.ok || !data.success) {
                alert(`Error: ${data.error || data.message || "Failed to process image"}`);
                return;
            }

            renderResults(data, threshold);
        } catch (err) {
            btnSpinner.classList.add("hidden");
            identifyBtn.disabled = false;
            alert(`Network or Server Error: ${err.message}`);
        }
    }

    function renderResults(data, threshold) {
        idleState.classList.add("hidden");
        resultsContainer.classList.remove("hidden");

        appliedThreshold.textContent = `${Math.round(threshold * 100)}%`;
        latencyVal.textContent = `${data.inference_time_ms || 12.0} ms`;

        // Format Badge
        if (inputFormatBadge) {
            const fmt = (data.image_format || "PNG").toUpperCase();
            inputFormatBadge.textContent = `${fmt} Format`;
        }

        const conf = typeof data.confidence_percent === "number" ? data.confidence_percent : 0;
        const isAccepted = data.is_accepted !== false && conf >= 40.0;
        const plant = data.plant;



        // Render Candidates: Display whenever predictions are available
        candidatesList.innerHTML = "";
        if (data.top_predictions && data.top_predictions.length > 0) {
            if (candidatesBox) candidatesBox.classList.remove("hidden");
            data.top_predictions.forEach(c => {
                const tag = document.createElement("div");
                tag.className = "candidate-tag";
                tag.innerHTML = `<span>${c.plant}</span> <strong>${c.confidence_percent}%</strong>`;
                candidatesList.appendChild(tag);
            });
        } else {
            if (candidatesBox) candidatesBox.classList.add("hidden");
        }

        const info = data.ayurvedic_info || data.suggested_info || {};

        // 4 Strict Confidence Ranges:
        // Range 1: 80% to 100%
        // Range 2: 50% to below 80%
        // Range 3: 40% to below 50%
        // Range 4: Confidence below 40%
        if (conf >= 80.0) {
            // Range 1: 80% to 100%
            uncertainBanner.classList.add("hidden");
            statusBanner.style.background = "linear-gradient(135deg, #093422 0%, #134e32 100%)";
            statusBadge.textContent = data.status_badge || "Identified Plant";
            statusBadge.style.color = "#6ee7b7";
            plantTitle.textContent = data.result_text || `Identified plant: ${plant}`;
            if (confidenceSubtitle) {
                confidenceSubtitle.textContent = data.display_message || `Identified plant: ${plant} (${conf.toFixed(2)}% confidence)`;
            }
            if (confidenceCircle) {
                confidenceCircle.style.borderColor = "#10b981";
                confidenceCircle.style.boxShadow = "0 0 16px rgba(16, 185, 129, 0.35)";
            }
            if (confidenceLabel) confidenceLabel.textContent = "Confidence";
            confidenceNumber.textContent = `${Math.round(conf)}%`;
        } else if (conf >= 50.0) {
            // Range 2: 50% to below 80%
            uncertainBanner.classList.add("hidden");
            statusBanner.style.background = "linear-gradient(135deg, #1e293b 0%, #334155 100%)";
            statusBadge.textContent = data.status_badge || "Lower Confidence Prediction";
            statusBadge.style.color = "#fde68a";
            plantTitle.textContent = data.result_text || `Predicted plant: ${plant} (lower confidence)`;
            if (confidenceSubtitle) {
                confidenceSubtitle.textContent = data.display_message || `Predicted plant: ${plant} (${conf.toFixed(2)}% confidence)`;
            }
            if (confidenceCircle) {
                confidenceCircle.style.borderColor = "#f59e0b";
                confidenceCircle.style.boxShadow = "0 0 16px rgba(245, 158, 11, 0.35)";
            }
            if (confidenceLabel) confidenceLabel.textContent = "Confidence";
            confidenceNumber.textContent = `${Math.round(conf)}%`;
        } else if (conf >= 40.0) {
            // Range 3: 40% to below 50%
            uncertainBanner.classList.add("hidden");
            statusBanner.style.background = "linear-gradient(135deg, #372013 0%, #4a2810 100%)";
            statusBadge.textContent = data.status_badge || "Low Confidence Prediction";
            statusBadge.style.color = "#fdba74";
            plantTitle.textContent = data.result_text || `Looks like ${plant}, but confidence is low.`;
            if (confidenceSubtitle) {
                confidenceSubtitle.textContent = data.display_message || `Looks like ${plant}, but confidence is low. (${conf.toFixed(2)}% confidence)`;
            }
            if (confidenceCircle) {
                confidenceCircle.style.borderColor = "#f97316";
                confidenceCircle.style.boxShadow = "0 0 16px rgba(249, 115, 22, 0.35)";
            }
            if (confidenceLabel) confidenceLabel.textContent = "Confidence";
            confidenceNumber.textContent = `${Math.round(conf)}%`;
        } else {
            // Range 4: Confidence below 40%
            const candidateName = data.plant || data.candidate_plant || data.raw_candidate;
            if (candidateName) {
                // Resolved closest candidate for user input: provide answer with advisory
                uncertainBanner.classList.remove("hidden");
                uncertainMessage.textContent = `Confidence score is ${conf.toFixed(1)}%. Showing closest candidate match based on leaf morphology. Ensure good lighting and a centered single leaf for higher confidence.`;
                statusBanner.style.background = "linear-gradient(135deg, #372013 0%, #4a2810 100%)";
                statusBadge.textContent = "Estimated Match";
                statusBadge.style.color = "#fdba74";
                plantTitle.textContent = (data.result_text && !data.result_text.includes("clear image")) 
                    ? data.result_text 
                    : `Estimated Candidate: ${candidateName}`;
                if (confidenceSubtitle) {
                    confidenceSubtitle.textContent = `Diagnostic confidence: ${conf.toFixed(2)}% (Closest botanical candidate)`;
                }
                if (confidenceCircle) {
                    confidenceCircle.style.borderColor = "#f97316";
                    confidenceCircle.style.boxShadow = "0 0 16px rgba(249, 115, 22, 0.35)";
                }
                if (confidenceLabel) confidenceLabel.textContent = "Diagnostic";
                confidenceNumber.textContent = `${Math.round(conf)}%`;
            } else {
                uncertainBanner.classList.remove("hidden");
                uncertainMessage.textContent = "Confidence is below 40%. The model cannot reliably identify this image as a supported plant. Please provide a clear, well-lit leaf image.";
                statusBanner.style.background = "linear-gradient(135deg, #381313 0%, #200a0a 100%)";
                statusBadge.textContent = "Image Unclear";
                statusBadge.style.color = "#fca5a5";
                plantTitle.textContent = "Please provide a clear image as input.";
                if (confidenceSubtitle) {
                    confidenceSubtitle.textContent = `Diagnostic confidence: ${conf.toFixed(2)}% (Separated diagnostic metric; below 40% identification threshold)`;
                }
                if (confidenceCircle) {
                    confidenceCircle.style.borderColor = "#ef4444";
                    confidenceCircle.style.boxShadow = "0 0 16px rgba(239, 68, 68, 0.35)";
                }
                if (confidenceLabel) confidenceLabel.textContent = "Diagnostic";
                confidenceNumber.textContent = `${Math.round(conf)}%`;
            }
        }

        // Progress bar update
        const progBar = document.getElementById("confidenceProgressBar");
        if (progBar) {
            progBar.style.width = `${Math.min(100, Math.max(0, conf))}%`;
            if (conf >= 80) progBar.style.background = "linear-gradient(90deg, #10b981, #059669)";
            else if (conf >= 50) progBar.style.background = "linear-gradient(90deg, #f59e0b, #d97706)";
            else progBar.style.background = "linear-gradient(90deg, #f97316, #ea580c)";
        }

        // View Full Monograph Profile Link
        const viewFullBtn = document.getElementById("viewFullProfileBtn");
        if (viewFullBtn) {
            const resolvedTarget = data.plant_slug || data.plant_id || data.plant || data.candidate_plant || data.raw_candidate;
            if (resolvedTarget) {
                viewFullBtn.classList.remove("hidden");
                viewFullBtn.href = `/plant/${encodeURIComponent(resolvedTarget)}`;
            } else {
                viewFullBtn.classList.add("hidden");
            }
        }

        // Result Favorite Button
        const resultFavBtn = document.getElementById("resultFavBtn");
        if (resultFavBtn) {
            if (isAccepted && data.plant_id) {
                resultFavBtn.classList.remove("hidden");
                resultFavBtn.onclick = () => togglePlantFavorite(data.plant_id, resultFavBtn);
            } else {
                resultFavBtn.classList.add("hidden");
            }
        }

        // Feedback Setup
        const feedbackWidget = document.getElementById("feedbackWidget");
        const fbYesBtn = document.getElementById("fbYesBtn");
        const fbNoBtn = document.getElementById("fbNoBtn");
        const fbReasonForm = document.getElementById("fbReasonForm");
        const submitFbBtn = document.getElementById("submitFbBtn");
        const fbThankYou = document.getElementById("fbThankYou");

        if (feedbackWidget) {
            feedbackWidget.classList.remove("hidden");
            if (fbReasonForm) fbReasonForm.classList.add("hidden");
            if (fbThankYou) fbThankYou.classList.add("hidden");

            if (fbYesBtn) {
                fbYesBtn.onclick = async () => {
                    await sendFeedback(data.history_id, data.plant_id, true, null, "User confirmed identification was helpful.");
                    if (fbReasonForm) fbReasonForm.classList.add("hidden");
                    if (fbThankYou) fbThankYou.classList.remove("hidden");
                };
            }

            if (fbNoBtn) {
                fbNoBtn.onclick = () => {
                    if (fbReasonForm) fbReasonForm.classList.toggle("hidden");
                };
            }

            if (submitFbBtn) {
                submitFbBtn.onclick = async () => {
                    const checkedRadio = document.querySelector('input[name="fbReason"]:checked');
                    const reason = checkedRadio ? checkedRadio.value : "Other";
                    const comment = document.getElementById("fbComment")?.value || "";
                    await sendFeedback(data.history_id, data.plant_id, false, reason, comment);
                    if (fbReasonForm) fbReasonForm.classList.add("hidden");
                    if (fbThankYou) fbThankYou.classList.remove("hidden");
                };
            }
        }

        // Display botanical monograph profile
        const showAyurvedic = (isAccepted || Boolean(data.candidate_plant || data.raw_candidate)) && info && (info.botanical_name || info.found || info.plant_parts);
        if (showAyurvedic) {
            ayurvedicCard.classList.remove("hidden");
            infoBotanical.textContent = info.botanical_name || "N/A";
            infoFamily.textContent = info.family || "N/A";
            infoCommon.textContent = info.common_names || "N/A";
            infoParts.textContent = info.plant_parts || "N/A";
            infoUses.textContent = info.traditionally_documented_uses || "N/A";
            infoPreparation.textContent = info.traditional_preparation || "N/A";
            infoPrecautions.textContent = info.precautions || "N/A";
            if (infoHowToUse) {
                infoHowToUse.textContent = info.how_humans_can_use || info.traditional_preparation || info.traditionally_documented_uses || "N/A";
            }
            if (infoReferences) {
                infoReferences.textContent = info.reference_sources || "N/A";
            }
            if (info.disclaimer) {
                disclaimerText.textContent = info.disclaimer;
            }
        } else {
            ayurvedicCard.classList.add("hidden");
        }

        resultsContainer.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

    async function sendFeedback(historyId, plantId, isHelpful, reason, comment) {
        try {
            await fetch("/api/feedback", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    history_id: historyId,
                    plant_id: plantId,
                    is_helpful: isHelpful,
                    reason: reason,
                    comment: comment
                })
            });
            if (typeof showToast === "function") {
                showToast("Feedback submitted successfully. Thank you!", "success");
            }
        } catch (err) {
            console.error("Feedback error:", err);
        }
    }

    // ---------------------------------------------------------
    // Botanical Specimen & Plant Visual Gallery Controls
    // ---------------------------------------------------------
    function initIdentifyGallery() {
        const galleryGrid = document.getElementById("specimensGrid");
        if (!galleryGrid) return;

        const cards = galleryGrid.querySelectorAll(".specimen-card");
        const filterTabs = document.querySelectorAll(".gallery-filter-tabs .tab-btn");
        const searchInput = document.getElementById("gallerySearchInput");
        const emptyState = document.getElementById("galleryEmptyState");

        // Test in AI button click inside gallery card
        galleryGrid.addEventListener("click", (e) => {
            const testBtn = e.target.closest(".btn-action-test");
            if (testBtn) {
                const cls = testBtn.getAttribute("data-class");
                const num = parseInt(testBtn.getAttribute("data-num") || "0", 10);
                const imgUrl = testBtn.getAttribute("data-img-url");
                if (cls) {
                    loadAndTestSample(cls, num);
                    window.scrollTo({ top: 120, behavior: "smooth" });
                } else if (imgUrl) {
                    loadAndTestUrl(imgUrl);
                    window.scrollTo({ top: 120, behavior: "smooth" });
                }
            }
        });

        // Filtering logic
        let currentFilter = "all";
        let currentQuery = "";

        function applyFilter() {
            let visibleCount = 0;
            cards.forEach(card => {
                const status = card.getAttribute("data-status"); // "available" or "unavailable"
                const name = card.getAttribute("data-name") || "";
                const sci = card.getAttribute("data-scientific") || "";

                const matchesFilter = (currentFilter === "all") || (status === currentFilter);
                const matchesSearch = !currentQuery || name.includes(currentQuery) || sci.includes(currentQuery);

                if (matchesFilter && matchesSearch) {
                    card.classList.remove("hidden");
                    visibleCount++;
                } else {
                    card.classList.add("hidden");
                }
            });

            if (emptyState) {
                if (visibleCount === 0) {
                    emptyState.classList.remove("hidden");
                } else {
                    emptyState.classList.add("hidden");
                }
            }
        }

        // Tab click
        filterTabs.forEach(tab => {
            tab.addEventListener("click", () => {
                filterTabs.forEach(t => t.classList.remove("active"));
                tab.classList.add("active");
                currentFilter = tab.getAttribute("data-filter") || "all";
                applyFilter();
            });
        });

        // Search input
        if (searchInput) {
            searchInput.addEventListener("input", (e) => {
                currentQuery = e.target.value.trim().toLowerCase();
                applyFilter();
            });
        }
    }

    // Initialize Gallery and Explorer
    initIdentifyGallery();
    initDatasetExplorer();
});
