(function (global) {
    const EMAIL_REGEX = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    const USERNAME_REGEX = /^[a-zA-Z0-9_.-]{3,80}$/;

    function setFieldState(inputEl, errorEl, message) {
        if (message) {
            inputEl.classList.add("is-invalid");
            inputEl.classList.remove("is-valid");
            errorEl.textContent = message;
            errorEl.classList.remove("hidden");
            return false;
        }
        inputEl.classList.remove("is-invalid");
        inputEl.classList.add("is-valid");
        errorEl.textContent = "";
        errorEl.classList.add("hidden");
        return true;
    }

    function validateAuthIdentifier(inputEl, errorEl, emptyMessage) {
        const val = inputEl.value.trim();
        if (!val) {
            return setFieldState(inputEl, errorEl, emptyMessage || "Please enter your email address or username.");
        }
        if (/\s/.test(val)) {
            return setFieldState(inputEl, errorEl, "Email or username cannot contain spaces.");
        }
        if (val.includes("@")) {
            if (!EMAIL_REGEX.test(val)) {
                return setFieldState(inputEl, errorEl, "Please enter a valid email address (e.g. name@domain.com).");
            }
        } else if (!USERNAME_REGEX.test(val)) {
            return setFieldState(inputEl, errorEl, "Username must be 3–80 characters (letters, numbers, _, ., -).");
        }
        return setFieldState(inputEl, errorEl, "");
    }

    function validatePasswordLength(inputEl, errorEl, emptyMessage) {
        const val = inputEl.value;
        if (!val) {
            return setFieldState(inputEl, errorEl, emptyMessage || "Please enter your password.");
        }
        if (val.length < 6) {
            return setFieldState(inputEl, errorEl, "Password must be at least 6 characters long.");
        }
        return setFieldState(inputEl, errorEl, "");
    }

    function bindPasswordToggle(toggleBtn, passwordInput) {
        if (!toggleBtn || !passwordInput) return;
        toggleBtn.addEventListener("click", () => {
            const isPw = passwordInput.type === "password";
            passwordInput.type = isPw ? "text" : "password";
            toggleBtn.textContent = isPw ? "🙈" : "👁️";
        });
    }

    global.AyurAuthValidation = {
        setFieldState,
        validateAuthIdentifier,
        validatePasswordLength,
        bindPasswordToggle
    };
})(window);
