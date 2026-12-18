"use strict";

const liveServerPorts = new Set(["5500", "5501"]);
const API_BASE_URL = (
    ["localhost", "127.0.0.1"].includes(window.location.hostname)
    && liveServerPorts.has(window.location.port)
)
    ? `${window.location.protocol}//127.0.0.1:8000`
    : "";
const TOKEN_KEY = "civiccare_access_token";

document.addEventListener("DOMContentLoaded", () => {
    const loginTab = document.getElementById("login-tab");
    const registerTab = document.getElementById("register-tab");
    const loginForm = document.getElementById("login-panel");
    const registerForm = document.getElementById("register-panel");
    const tabs = document.querySelector(".auth-tabs");
    const messageBox = document.getElementById("auth-message");

    function showMessage(message, type = "info", target = messageBox) {
        if (!target) return;

        target.textContent = message;
        target.className = "auth-message";

        if (type === "error") {
            target.classList.add("error");
        } else if (type === "success") {
            target.classList.add("success");
        }

        target.hidden = false;
    }

    function clearMessage(target = messageBox) {
        if (!target) return;

        target.hidden = true;
        target.textContent = "";
        target.className = "auth-message";
    }

    function switchTab(showLogin) {
        if (!loginForm || !registerForm || !loginTab || !registerTab) return;

        if (tabs) tabs.hidden = false;
        loginForm.hidden = !showLogin;
        registerForm.hidden = showLogin;

        loginTab.classList.toggle("active", showLogin);
        registerTab.classList.toggle("active", !showLogin);

        loginTab.setAttribute("aria-selected", String(showLogin));
        registerTab.setAttribute("aria-selected", String(!showLogin));

        clearMessage();
    }

    loginTab?.addEventListener("click", () => switchTab(true));
    registerTab?.addEventListener("click", () => switchTab(false));

    async function readResponse(response) {
        const text = await response.text();

        if (!text) return {};

        try {
            return JSON.parse(text);
        } catch {
            return { detail: text };
        }
    }

    async function authenticate(email, password, expectedRole) {
        const formData = new URLSearchParams();
        formData.append("username", email);
        formData.append("password", password);

        const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded"
            },
            body: formData.toString()
        });

        const data = await readResponse(response);

        if (!response.ok) {
            throw new Error(response.status === 401
                ? "Email or password is incorrect. Please try again."
                : "Sign-in is temporarily unavailable. Please try again later.");
        }

        if (!data.access_token) {
            throw new Error("Sign-in is temporarily unavailable. Please try again later.");
        }

        // Read the authenticated user's role from the protected profile API.
        const profileResponse = await fetch(`${API_BASE_URL}/api/users/me`, {
            headers: {
                Authorization: `Bearer ${data.access_token}`
            }
        });

        const profile = await readResponse(profileResponse);

        if (!profileResponse.ok) {
            throw new Error("We couldn't verify your account. Please try again.");
        }

        if (!["citizen", "authority"].includes(profile.role)) {
            throw new Error("We couldn't find a matching CivicCare portal for this account.");
        }

        return {
            token: data.access_token,
            profile
        };
    }

    function setupLoginForm(form, expectedRole) {
        if (!form) return;

        const formMessageBox = expectedRole === "authority"
            ? document.getElementById("authority-auth-message")
            : messageBox;

        form.addEventListener("submit", async event => {
            event.preventDefault();
            clearMessage(formMessageBox);

            const emailInput = form.querySelector('input[type="email"]');
            const passwordInput = form.querySelector('input[type="password"]');

            const email = emailInput?.value.trim() || "";
            const password = passwordInput?.value || "";

            if (!email || !password) {
                showMessage(
                    "Please enter your email address and password.",
                    "error",
                    formMessageBox
                );
                return;
            }

            const submitButton = form.querySelector('button[type="submit"]');
            const originalText = submitButton?.textContent || "Sign in";

            if (submitButton) {
                submitButton.disabled = true;
                submitButton.textContent = "Signing in...";
            }

            try {
                const { token, profile } = await authenticate(
                    email,
                    password,
                    expectedRole
                );

                if (profile.role !== expectedRole) {
                    throw new Error(
                        expectedRole === "citizen"
                            ? "This is an authority account. Please use the authority portal."
                            : "This is a citizen account. Please use the citizen portal."
                    );
                }

                sessionStorage.setItem(TOKEN_KEY, token);

                showMessage(
                    "Sign-in successful. Opening your dashboard...",
                    "success",
                    formMessageBox
                );

                const destination = expectedRole === "authority"
                    ? "authority-dashboard.html"
                    : "citizen-dashboard.html";

                window.location.replace(destination);

            } catch (error) {
                console.error("Login error:", error);

                const errorMessage = String(error?.message || "");
                const message = errorMessage.includes("Please use the")
                    ? errorMessage
                    : "We couldn't sign you in. Check your details and try again.";

                showMessage(
                    message,
                    "error",
                    formMessageBox
                );
            } finally {
                if (submitButton) {
                    submitButton.disabled = false;
                    submitButton.textContent = originalText;
                }
            }
        });
    }

    // Citizen registration
    if (registerForm) {
        registerForm.addEventListener("submit", async event => {
            event.preventDefault();
            clearMessage();

            const fullName = document.getElementById("register-name")?.value.trim() || "";
            const email = document.getElementById("register-email")?.value.trim() || "";
            const password = document.getElementById("register-password")?.value || "";

            if (!fullName || !email || !password) {
                showMessage("Please complete all required fields.", "error");
                return;
            }

            if (password.length < 8) {
                showMessage(
                    "Your password must contain at least 8 characters.",
                    "error"
                );
                return;
            }

            const submitButton = registerForm.querySelector('button[type="submit"]');
            const originalText = submitButton?.textContent || "Create account";

            if (submitButton) {
                submitButton.disabled = true;
                submitButton.textContent = "Creating account...";
            }

            try {
                const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        full_name: fullName,
                        email,
                        password
                    })
                });

                const data = await readResponse(response);
                if (!response.ok) {
                    throw new Error(
                        data.detail ||
                        "Your account couldn't be created. Please review your details and try again."
                    );
                }

                registerForm.reset();
                const loginEmail = document.getElementById("login-email");
                if (loginEmail) loginEmail.value = email;
                switchTab(true);
                showMessage(data.message, "success");

            } catch (error) {
                console.error("Registration error:", error);

                showMessage(
                    error.message ||
                    "Your account couldn't be created. Please review your details and try again.",
                    "error"
                );
            } finally {
                if (submitButton) {
                    submitButton.disabled = false;
                    submitButton.textContent = originalText;
                }
            }
        });
    }

    // Citizen login
    setupLoginForm(loginForm, "citizen");

    // Authority login: activated when the authority form is added to index.html.
    const authorityLoginForm = document.getElementById("authority-login-panel");
    setupLoginForm(authorityLoginForm, "authority");

    // Footer year
    const yearElement = document.querySelector(".footer > span");

    if (yearElement) {
        yearElement.textContent =
            `© ${new Date().getFullYear()} CivicCare AI · Built for better communities`;
    }

    console.info("CivicCare AI authentication initialized.");
});
