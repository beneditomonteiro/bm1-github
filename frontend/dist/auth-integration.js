class BM1AuthIntegration {
    constructor() {
        // Nginx routes /api/auth/ to the user-manager service
        this.userManagerApiUrl = '/api/auth';
        this.currentUser = null;
    }

    async registerUser(userData) {
        const response = await fetch(`${this.userManagerApiUrl}/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(userData),
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Registration failed');
        }
        return { success: true };
    }

    async loginUser(email, password) {
        const response = await fetch(`${this.userManagerApiUrl}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password }),
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Login failed');
        }

        this.currentUser = data.userInfo;
        localStorage.setItem('bm1_user_data', JSON.stringify(this.currentUser));
        localStorage.setItem('bm1_user_authenticated', 'true');

        return { success: true, userData: this.currentUser };
    }

    // --- NEW: Password Recovery Functions ---
    async requestPasswordRecoveryAPI(email) {
        const response = await fetch(`${this.userManagerApiUrl}/password-recovery`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: email })
        });
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || 'Failed to request password recovery');
        }
        return await response.json();
    }

    async resetPasswordAPI(token, newPassword) {
        const response = await fetch(`${this.userManagerApiUrl}/reset-password`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token: token, new_password: newPassword })
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Failed to reset password');
        }
        return data;
    }

    logout() {
        localStorage.removeItem('bm1_user_data');
        localStorage.removeItem('bm1_user_authenticated');
        this.currentUser = null;
    }

    isAuthenticated() {
        return localStorage.getItem('bm1_user_authenticated') === 'true';
    }

    getCurrentUser() {
        if (this.currentUser) return this.currentUser;
        const data = localStorage.getItem('bm1_user_data');
        if (data) {
            this.currentUser = JSON.parse(data);
            return this.currentUser;
        }
        return null;
    }
}

// Global instance
window.bm1AuthIntegration = new BM1AuthIntegration();