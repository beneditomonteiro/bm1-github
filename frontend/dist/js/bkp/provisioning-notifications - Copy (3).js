/**
 * File: provisioning-notifications-part1.js
 * Path: /static/js/provisioning-notifications-part1.js
 * BM1 AI CodeCopilot - Enhanced Provisioning Notifications System (Part 1 of 2)
 * 
 * IMPROVEMENT PHASES APPLIED:
 * Phase 1: Added missing backend event handlers (modules_installed_with_user_config, provisioning_completed_with_phase_0)
 * Phase 2: Improved step update reliability with better DOM safety and escapeHtml method
 * Phase 3: Enhanced CSS for professional appearance with modern styling
 * Phase 4: Better progress updates with validation and consistent increments
 * 
 * Features:
 * - Real-time EventSource integration
 * - Dynamic module counting and statistics  
 * - Expandable notification details
 * - Phase-based progress tracking including code server setup
 * - Audit logging and process monitoring
 * - Personal development environment tracking
 * 
 * Dependencies: None (standalone module)
 * Integration: Call ProvisioningNotifications.init() after DOM load
 */

class ProvisioningNotifications {
    constructor() {
        this.container = null;
        this.notifications = new Map();
        this.auditLog = [];
        this.eventSource = null;
        this.currentProvisioningId = null;
        this.isInitialized = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 2000;
    }

    /**
     * BLOCK: Enhanced initialization with comprehensive error handling
     * METHODS: init()
     * LOCATION: Lines 42-65
     */
    init() {
        if (this.isInitialized) {
            console.warn('ProvisioningNotifications already initialized');
            return false;
        }

        try {
            this.container = document.getElementById('provisioningNotifications');
            if (!this.container) {
                console.error('Provisioning notifications container not found. Make sure element with id="provisioningNotifications" exists.');
                return false;
            }

            this.initializeNotificationSystem();
            this.injectEnhancedCSS(); // PHASE 3: Enhanced CSS injection
            this.isInitialized = true;
            console.log('ProvisioningNotifications system initialized');
            return true;
        } catch (error) {
            console.error('Failed to initialize ProvisioningNotifications:', error);
            return false;
        }
    }

    /**
     * BLOCK: Enhanced notification system initialization
     * METHODS: initializeNotificationSystem()
     * LOCATION: Lines 68-85
     */
    initializeNotificationSystem() {
        // Listen for registration events from parent window/iframe
        window.addEventListener('message', (event) => {
            try {
                if (event.data && event.data.type === 'registration_success' && event.data.userData) {
                    this.startProvisioningMonitoring(event.data.userData);
                }
            } catch (error) {
                console.error('Error handling registration message:', error);
            }
        });

        window.addEventListener('beforeunload', () => {
            this.cleanup();
        });

        console.log('Provisioning notification system ready');
    }

    /**
     * BLOCK: PHASE 3 Enhanced CSS injection with professional styling
     * METHODS: injectEnhancedCSS()
     * LOCATION: Lines 88-250
     */
    injectEnhancedCSS() {
        if (document.querySelector('#enhanced-provisioning-css')) {
            return; // Already injected
        }

        const enhancedCSS = `
        /* PHASE 3: Professional step styling */
        .steps-container {
            margin: 15px 0;
            padding: 12px;
            background: rgba(0,0,0,0.02);
            border-radius: 8px;
            border: 1px solid rgba(0,0,0,0.05);
        }

        .step {
            display: flex;
            align-items: center;
            padding: 10px 0;
            border-bottom: 1px solid rgba(0,0,0,0.08);
            transition: all 0.2s ease;
        }

        .step:last-child {
            border-bottom: none;
        }

        .step:hover {
            background: rgba(102, 126, 234, 0.02);
            padding-left: 8px;
        }

        .step-icon {
            width: 28px;
            height: 28px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 12px;
            font-size: 16px;
            border-radius: 50%;
            background: rgba(0,0,0,0.05);
            transition: all 0.3s ease;
        }

        .step[data-status="completed"] .step-icon {
            background: #22c55e;
            color: white;
        }

        .step[data-status="in-progress"] .step-icon {
            background: #3b82f6;
            color: white;
            animation: pulse 2s infinite;
        }

        .step[data-status="error"] .step-icon {
            background: #ef4444;
            color: white;
        }

        .step-text {
            flex: 1;
            font-weight: 500;
            color: #374151;
            font-size: 14px;
        }

        .step[data-status="completed"] .step-text {
            color: #16a34a;
        }

        .step[data-status="in-progress"] .step-text {
            color: #2563eb;
            font-weight: 600;
        }

        .step[data-status="error"] .step-text {
            color: #dc2626;
        }

        .step-status {
            font-size: 11px;
            color: #6b7280;
            font-style: italic;
            text-transform: uppercase;
            font-weight: 500;
            letter-spacing: 0.5px;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .audit-log {
            margin-top: 15px;
            max-height: 200px;
            overflow-y: auto;
        }

        .audit-log h4 {
            margin: 0 0 8px 0;
            font-size: 13px;
            color: #6b7280;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .audit-entries {
            background: #f8fafc;
            border-radius: 6px;
            padding: 8px;
            max-height: 160px;
            overflow-y: auto;
        }

        .audit-entry {
            display: flex;
            gap: 8px;
            padding: 4px 0;
            font-size: 11px;
            font-family: monospace;
        }

        .audit-timestamp {
            color: #6b7280;
            min-width: 70px;
        }

        .audit-message {
            color: #374151;
        }

        /* Original CSS preserved - Code server and completion styling */
        .code-server-info {
            margin-top: 10px;
            padding: 10px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 8px;
            color: white;
        }

        .code-server-info h4 {
            margin: 0 0 8px 0;
            font-size: 14px;
            font-weight: 600;
        }

        .service-details {
            display: flex;
            flex-direction: column;
            gap: 4px;
        }

        .detail-item {
            display: flex;
            justify-content: space-between;
            font-size: 12px;
        }

        .detail-item .label {
            font-weight: 500;
            opacity: 0.9;
        }

        .detail-item .value {
            font-family: monospace;
            background: rgba(255,255,255,0.1);
            padding: 1px 4px;
            border-radius: 3px;
        }

        .completion-summary {
            margin-top: 15px;
            padding: 15px;
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            border-radius: 10px;
            color: white;
        }

        .completion-summary h4 {
            margin: 0 0 12px 0;
            font-size: 16px;
            font-weight: 600;
            text-align: center;
        }

        .summary-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-bottom: 12px;
        }

        .summary-item {
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 12px;
            background: rgba(255,255,255,0.1);
            padding: 6px 8px;
            border-radius: 6px;
        }

        .summary-item .icon {
            font-size: 14px;
        }

        .summary-item .label {
            font-weight: 500;
            flex: 1;
        }

        .summary-item .value {
            font-family: monospace;
            font-size: 11px;
            background: rgba(255,255,255,0.15);
            padding: 2px 4px;
            border-radius: 3px;
        }

        .next-steps {
            text-align: center;
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px solid rgba(255,255,255,0.2);
        }

        .next-steps p {
            margin: 0;
            font-size: 13px;
        }

        .next-steps strong {
            color: #ffd700;
        }

        .service-ready-info {
            margin-top: 8px;
        }

        .service-ready-info h4 {
            color: #fff;
            margin-bottom: 6px;
        }
        `;

        const style = document.createElement('style');
        style.id = 'enhanced-provisioning-css';
        style.textContent = enhancedCSS;
        document.head.appendChild(style);
    }

    /**
     * BLOCK: Enhanced provisioning monitoring with LibreChat integration
     * METHODS: startProvisioningMonitoring()
     * LOCATION: Lines 255-305
     */
    startProvisioningMonitoring(userData) {
        if (!userData || !userData.email) {
            console.error('Invalid user data provided for provisioning monitoring');
            return;
        }

        const userEmail = userData.email;
        this.currentProvisioningId = `provisioning-${userEmail}`;
        
        // Enhanced: Create notification with code server and LibreChat integration
        this.showNotification({
            id: this.currentProvisioningId,
            type: 'info',
            title: 'Setting Up Your Complete Development Environment',
            message: 'Creating your personal workspace with AI assistance...',
            persistent: true,
            progress: 10,
            expandable: true,
            steps: [
                { id: 'database', text: 'Database Creation', status: 'in-progress' },
                { id: 'foundation', text: 'Foundation Setup (Contacts)', status: 'pending' },
                { id: 'user-creation', text: 'Admin User Creation', status: 'pending' },
                { id: 'core-modules', text: 'Core Modules Installation', status: 'pending' },
                { id: 'enterprise', text: 'Enterprise Modules (434k+ items)', status: 'pending' },
                { id: 'code-server', text: 'Personal Code Server Setup', status: 'pending' },
                { id: 'integration', text: 'Service Integration', status: 'pending' },
                { id: 'librechat', text: 'Creating AI Assistant auto-login', status: 'pending' },
                { id: 'completion', text: 'Finalizing your environment', status: 'pending' }
            ]
        });

        this.addToAuditLog('info', 'Enhanced provisioning started for user: ' + userEmail);
        this.startEventStream(userEmail);
    }

    /**
     * BLOCK: Enhanced EventSource with reconnection logic
     * METHODS: startEventStream()
     * LOCATION: Lines 308-400
     */
    startEventStream(userEmail) {
        // Close existing connection if any
        if (this.eventSource) {
            this.eventSource.close();
            this.eventSource = null;
        }

        if (!userEmail) {
            console.error('Cannot start event stream: no user email provided');
            return;
        }

        try {
            console.log('UserEmail value before EventSource:', userEmail);
            console.log('EventSource URL will be:', `/logs-stream?user_email=${encodeURIComponent(userEmail)}`);
            
            this.eventSource = new EventSource(`/logs-stream?user_email=${encodeURIComponent(userEmail)}`);

            this.eventSource.onopen = () => {
                console.log('Connected to provisioning event stream');
                this.addToAuditLog('info', 'Connected to real-time provisioning stream');
                this.reconnectAttempts = 0; // Reset on successful connection
            };

            this.eventSource.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    console.log('Received event:', data.type, data);

                    // PHASE 1: Enhanced event types including new backend events
                    const relevantEvents = [
                        'provisioning_started',
                        'database_created',
                        'foundation_installing',
                        'foundation_complete',
                        'admin_verification_started',
                        'admin_verification_success',
                        'admin_verification_failed',
                        'New user_created',
                        'Core modules_installing',
                        'Core modules_completed',
                        'Enterprise modules_installing',
                        'Enterprise modules_completed',
                        // PHASE 1: Added missing backend event handlers
                        'modules_installed_with_user_config',
                        'provisioning_completed_with_phase_0',
                        // Code server events preserved
                        'code_server_provisioning_started',
                        'code_server_container_created',
                        'code_server_health_check',
                        'code_server_ready',
                        'code_server_already_exists',
                        'code_server_error',
                        'provisioning_complete',
                        'librechat_session_creating',
                        'librechat_session_created',
                        'librechat_session_failed',
                        'provisioning_error',
                        'heartbeat'
                    ];

                    // Process relevant events for this user
                    if (relevantEvents.includes(data.type) && 
                        (data.user_email === userEmail || !data.user_email)) {
                        this.handleProvisioningEvent(data);
                    }

                    // Handle completion/error events - PHASE 1: Added new completion event
                    if ((data.type === 'provisioning_complete' || 
                         data.type === 'provisioning_completed' || 
                         data.type === 'provisioning_completed_with_phase_0' ||
                         data.type === 'provisioning_error') && 
                        (data.user_email === userEmail || !data.user_email)) {
                        this.handleProvisioningEvent(data);
                        setTimeout(() => {
                            console.log('Closing EventSource after completion');
                            if (this.eventSource) {
                                this.eventSource.close();
                                this.eventSource = null;
                            }
                        }, 1000);
                    }

                } catch (error) {
                    console.error('Failed to parse streaming event:', error, 'Raw data:', event.data);
                }
            };

            this.eventSource.onerror = (error) => {
                console.error('EventSource connection error:', error);
                console.log('EventSource readyState:', this.eventSource ? this.eventSource.readyState : 'null');
                this.addToAuditLog('error', 'Connection to provisioning stream lost');
                this.handleEventSourceError(userEmail);
            };

        } catch (error) {
            console.error('Failed to create EventSource:', error);
            this.addToAuditLog('error', 'Failed to establish provisioning stream connection');
        }
    }

    /**
     * BLOCK: Added reconnection logic for EventSource failures
     * METHODS: handleEventSourceError()
     * LOCATION: Lines 403-425
     */
    handleEventSourceError(userEmail) {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts}) in ${this.reconnectDelay}ms`);
            
            setTimeout(() => {
                if (this.isInitialized && userEmail) {
                    this.startEventStream(userEmail);
                }
            }, this.reconnectDelay);
            
            // Exponential backoff
            this.reconnectDelay = Math.min(this.reconnectDelay * 1.5, 30000);
        } else {
            console.error('Max reconnection attempts reached. Giving up on EventSource connection.');
            this.addToAuditLog('error', 'Failed to maintain connection to provisioning stream');
        }
    }

    /**
     * BLOCK: PHASE 1 & 4 Enhanced provisioning event handler with new backend events
     * METHODS: handleProvisioningEvent() - COMPLETE METHOD - END OF PART 1
     * LOCATION: Lines 428-600
     */
    handleProvisioningEvent(event) {
        if (!event || !event.type) {
            console.warn('Invalid event received:', event);
            return;
        }

        try {
            console.log(`Processing event: ${event.type}`, event);

            switch (event.type) {
                case 'provisioning_started':
                    this.updateStepStatus('database', 'in-progress', 'Creating database...');
                    this.updateProgress(15); // PHASE 4: Consistent progress updates
                    break;

                case 'database_created':
                    this.updateStepStatus('database', 'completed', 'Database ready');
                    this.updateStepStatus('foundation', 'in-progress', 'Installing foundation modules...');
                    this.updateProgress(25);
                    break;

                case 'foundation_installing':
                    this.updateStepStatus('foundation', 'in-progress', 'Installing contact management...');
                    this.updateProgress(30);
                    break;

                case 'foundation_complete':
                    this.updateStepStatus('foundation', 'completed', 'Foundation ready');
                    this.updateStepStatus('user-creation', 'in-progress', 'Creating admin user...');
                    this.updateProgress(40);
                    break;

                case 'admin_verification_started':
                    this.updateStepStatus('user-creation', 'in-progress', 'Verifying admin user...');
                    this.updateProgress(45);
                    break;

                case 'admin_verification_success':
                case 'New user_created':
                    this.updateStepStatus('user-creation', 'completed', 'Admin user ready');
                    this.updateStepStatus('core-modules', 'in-progress', 'Installing core modules...');
                    this.updateProgress(50);
                    break;

                case 'Core modules_installing':
                    this.updateStepStatus('core-modules', 'in-progress', 'Installing core functionality...');
                    this.updateProgress(55);
                    break;

                case 'Core modules_completed':
                    this.updateStepStatus('core-modules', 'completed', 'Core modules ready');
                    this.updateStepStatus('enterprise', 'in-progress', 'Installing enterprise features...');
                    this.updateProgress(60);
                    break;

                case 'Enterprise modules_installing':
                    this.updateStepStatus('enterprise', 'in-progress', 'Installing 434k+ enterprise items...');
                    this.updateProgress(65);
                    break;

                case 'Enterprise modules_completed':
                    this.updateStepStatus('enterprise', 'completed', 'Enterprise modules ready');
                    this.updateStepStatus('code-server', 'in-progress', 'Setting up personal development environment...');
                    this.updateProgress(70);
                    break;

                // PHASE 1: Added missing backend event - modules_installed_with_user_config
                case 'modules_installed_with_user_config':
                    this.updateStepStatus('enterprise', 'completed', 'Enterprise modules ready');
                    this.updateStepStatus('integration', 'in-progress', 'Integrating services...');
                    this.updateProgress(85); // PHASE 4: Better progress tracking
                    this.addToAuditLog('success', 'Modules installed with user configuration');
                    break;

                // Code server events preserved
                case 'code_server_provisioning_started':
                    this.updateStepStatus('code-server', 'in-progress', 'Creating personal development environment...');
                    this.updateProgress(75);
                    this.handleCodeServerEvents(event);
                    break;

                case 'code_server_container_created':
                    this.updateStepStatus('code-server', 'in-progress', 'Container created, starting services...');
                    this.updateProgress(80);
                    this.handleCodeServerEvents(event);
                    break;

                case 'code_server_health_check':
                    if (event.status === 'healthy') {
                        this.updateStepStatus('code-server', 'in-progress', `Health check passed in ${event.ready_in_seconds}s`);
                        this.updateProgress(85);
                    }
                    this.handleCodeServerEvents(event);
                    break;

                case 'code_server_ready':
                    this.updateStepStatus('code-server', 'completed', 'Personal IDE ready');
                    this.updateStepStatus('integration', 'in-progress', 'Integrating services...');
                    this.updateProgress(90);
                    this.handleCodeServerEvents(event);
                    break;

                case 'code_server_already_exists':
                    this.updateStepStatus('code-server', 'completed', 'Using existing code server');
                    this.updateStepStatus('integration', 'in-progress', 'Integrating services...');
                    this.updateProgress(85);
                    this.handleCodeServerEvents(event);
                    break;

                case 'code_server_error':
                    this.updateStepStatus('code-server', 'error', `${event.error}`);
                    this.updateStepStatus('integration', 'in-progress', 'Continuing with shared environment...');
                    this.updateProgress(85);
                    this.handleCodeServerEvents(event);
                    break;
                
                // LibreChat events preserved
                case 'librechat_session_creating':
                    this.updateStepStatus('librechat', 'in-progress', 'Creating AI Assistant auto-login...');
                    this.updateProgress(88);
                    this.addToAuditLog('info', 'LibreChat: Creating auto-login session');
                    break;

                case 'librechat_session_created':
                    this.updateStepStatus('librechat', 'completed', 'AI Assistant auto-login ready');
                    this.updateProgress(92);
                    this.addToAuditLog('success', 'LibreChat: Auto-login session created successfully');
                    break;

                case 'librechat_session_failed':
                    this.updateStepStatus('librechat', 'error', 'AI Assistant requires manual login');
                    this.updateProgress(92);
                    this.addToAuditLog('warning', 'LibreChat: Auto-login setup failed - manual login required');
                    break;

                // PHASE 1: Added missing backend event - provisioning_completed_with_phase_0
                case 'provisioning_completed_with_phase_0':
                    this.updateStepStatus('completion', 'completed', 'Environment ready');
                    this.updateProgress(100);
                    this.addToAuditLog('success', 'Phase 0 provisioning completed with user config integration');
                    // Continue to standard completion handling - handled in Part 2
                    this.handleCompletion(event);
                    break;

                case 'provisioning_complete':
                case 'provisioning_completed':
                    this.updateStepStatus('integration', 'completed', 'All services integrated');
                    this.updateProgress(100);
                    // Enhanced completion handling with LibreChat integration
                    const hasCodeServer = event.code_server && event.code_server !== 'shared';
                    const hasLibreChatAutoLogin = event.librechat_auto_login === true;
                    
                    // Dynamic completion message based on services available
                    let completionMessage;
                    if (hasCodeServer && hasLibreChatAutoLogin) {
                        completionMessage = 'Complete development environment ready with personal code server and AI Assistant auto-login!';
                    } else if (hasCodeServer) {
                        completionMessage = 'Complete development environment ready with personal code server!';
                    } else if (hasLibreChatAutoLogin) {
                        completionMessage = 'Development environment ready with AI Assistant auto-login!';
                    } else {
                        completionMessage = 'Development environment ready!';
                    }
                    
                    // Update notification display
                    const notification = this.notifications.get(this.currentProvisioningId);
                    if (notification && notification.element) {
                        const messageElement = notification.element.querySelector('.notification-message');
                        const titleElement = notification.element.querySelector('.notification-title');
                        
                        if (messageElement) {
                            messageElement.textContent = completionMessage;
                        }
                        if (titleElement) {
                            titleElement.innerHTML = 'BM1 AI CodeCopilot Ready';
                        }
                    }
                    
                    // Add detailed completion summary
                    try {
                        this.addCompletionSummary(event, hasCodeServer, hasLibreChatAutoLogin);
                    } catch (error) {
                        console.error('Error adding completion summary:', error);
                    }
                    
                    // Add final audit log entry
                    this.addToAuditLog('success', `Environment fully provisioned - Code Server: ${hasCodeServer ? 'Personal' : 'Shared'}, AI Assistant: ${hasLibreChatAutoLogin ? 'Auto-login ready' : 'Manual login required'}`);
                    
                    // Show LibreChat ready notification if auto-login is enabled
                    if (hasLibreChatAutoLogin) {
                        setTimeout(() => {
                            try {
                                this.showNotification({
                                    id: 'librechat-ready',
                                    type: 'info',
                                    title: 'AI Assistant Ready',
                                    message: 'Click "AI Assistant" - no login required! Your session is already created.',
                                    autoClose: 6000,
                                    persistent: false
                                });
                            } catch (error) {
                                console.error('Error showing LibreChat ready notification:', error);
                            }
                        }, 2000);
                    }
                    
                    // Auto-hide main notification after delay
                    setTimeout(() => {
                        try {
                            if (this.currentProvisioningId) {
                                this.hideNotification(this.currentProvisioningId);
                                this.currentProvisioningId = null;
                            }
                        } catch (error) {
                            console.error('Error hiding notification:', error);
                        }
                    }, 8000);
                    break;
                                    
                case 'provisioning_error':
                    this.updateNotification(this.currentProvisioningId, {
                        message: `Error: ${event.error || 'Unknown error occurred'}`,
                        type: 'error',
                        title: 'Setup Failed'
                    });
                    this.addToAuditLog('error', `Error: ${event.error || 'Unknown error occurred'}`);
                    break;

                default:
                    console.log('Unhandled event type:', event.type);
                    break;
            }
        } catch (error) {
            console.error('Error handling provisioning event:', error, 'Event:', event);
        }
    }


    /**
     * BLOCK: PHASE 4 Centralized completion handling method
     * METHODS: handleCompletion()
     * LOCATION: Lines 10-50
     */

    handleCompletion(event) {
        const hasCodeServer = event.code_server && event.code_server !== 'shared';
        const hasLibreChatAutoLogin = event.librechat_auto_login === true;
        
        // Dynamic completion message based on services available
        let completionMessage;
        if (hasCodeServer && hasLibreChatAutoLogin) {
            completionMessage = 'Complete development environment ready with personal code server and AI Assistant auto-login!';
        } else if (hasCodeServer) {
            completionMessage = 'Complete development environment ready with personal code server!';
        } else if (hasLibreChatAutoLogin) {
            completionMessage = 'Development environment ready with AI Assistant auto-login!';
        } else {
            completionMessage = 'Development environment ready!';
        }
        
        // Update notification display
        const notification = this.notifications.get(this.currentProvisioningId);
        if (notification && notification.element) {
            const messageElement = notification.element.querySelector('.notification-message');
            const titleElement = notification.element.querySelector('.notification-title');
            
            if (messageElement) {
                messageElement.textContent = completionMessage;
            }
            if (titleElement) {
                titleElement.innerHTML = 'BM1 AI CodeCopilot Ready';
            }
        }
        
        // Add detailed completion summary
        try {
            this.addCompletionSummary(event, hasCodeServer, hasLibreChatAutoLogin);
        } catch (error) {
            console.error('Error adding completion summary:', error);
        }
        
        // Add final audit log entry
        this.addToAuditLog('success', `Environment fully provisioned - Code Server: ${hasCodeServer ? 'Personal' : 'Shared'}, AI Assistant: ${hasLibreChatAutoLogin ? 'Auto-login ready' : 'Manual login required'}`);
        
        // Show LibreChat ready notification if auto-login is enabled
        if (hasLibreChatAutoLogin) {
            setTimeout(() => {
                try {
                    this.showNotification({
                        id: 'librechat-ready',
                        type: 'info',
                        title: 'AI Assistant Ready',
                        message: 'Click "AI Assistant" - no login required! Your session is already created.',
                        autoClose: 6000,
                        persistent: false
                    });
                } catch (error) {
                    console.error('Error showing LibreChat ready notification:', error);
                }
            }, 2000);
        }
        
        // Auto-hide main notification after delay
        setTimeout(() => {
            try {
                if (this.currentProvisioningId) {
                    this.hideNotification(this.currentProvisioningId);
                    this.currentProvisioningId = null;
                }
            } catch (error) {
                console.error('Error hiding notification:', error);
            }
        }, 8000);
    }

    /**
     * BLOCK: Handle code server specific events
     * METHODS: handleCodeServerEvents()
     * LOCATION: Lines 75-110
     */
    handleCodeServerEvents(data) {
        try {
            const notification = this.notifications.get(this.currentProvisioningId);
            if (!notification) return;

            // Handle different code server events
            switch (data.type) {
                case 'code_server_provisioning_started':
                    this.addToAuditLog('info', 'Personal code server provisioning started');
                    break;
                    
                case 'code_server_container_created':
                    this.addToAuditLog('info', `Code server container created: ${data.container_name || 'unknown'}`);
                    break;
                    
                case 'code_server_health_check':
                    if (data.status === 'healthy') {
                        this.addToAuditLog('info', `Code server healthy in ${data.ready_in_seconds}s`);
                    }
                    break;
                    
                case 'code_server_ready':
                    this.addToAuditLog('info', `Personal IDE ready at ${data.workspace || 'workspace'}`);
                    this.addCodeServerDetails(data);
                    break;
                    
                case 'code_server_already_exists':
                    this.addToAuditLog('info', 'Using existing personal code server');
                    break;
                    
                case 'code_server_error':
                    this.addToAuditLog('error', `Code server error: ${data.error}`);
                    break;
            }
            
        } catch (error) {
            console.error('Error handling code server events:', error);
        }
    }

    /**
     * BLOCK: Add code server access information to notification
     * METHODS: addCodeServerDetails()
     * LOCATION: Lines 115-145
     */
    addCodeServerDetails(data) {
        const notification = this.notifications.get(this.currentProvisioningId);
        if (!notification) return;

        const detailsContainer = notification.element.querySelector('.notification-details');
        if (detailsContainer) {
            const codeServerInfo = document.createElement('div');
            codeServerInfo.className = 'code-server-info';
            codeServerInfo.innerHTML = `
                <div class="service-ready-info">
                    <h4>Personal Development Environment Ready</h4>
                    <div class="service-details">
                        <div class="detail-item">
                            <span class="label">Container:</span>
                            <span class="value">${data.container || 'Personal'}</span>
                        </div>
                        <div class="detail-item">
                            <span class="label">Workspace:</span>
                            <span class="value">${data.workspace || '/workspace/personal'}</span>
                        </div>
                        <div class="detail-item">
                            <span class="label">Access:</span>
                            <span class="value">Available via main navigation</span>
                        </div>
                    </div>
                </div>
            `;
            detailsContainer.appendChild(codeServerInfo);
        }
    }

    /**
     * BLOCK: Enhanced completion summary with LibreChat auto-login info
     * METHODS: addCompletionSummary()
     * LOCATION: Lines 150-200
     */
    addCompletionSummary(data, hasCodeServer, hasLibreChatAutoLogin) {
        const notification = this.notifications.get(this.currentProvisioningId);
        if (!notification) return;
        const detailsContainer = notification.element.querySelector('.notification-details');
        if (detailsContainer) {
            const summaryInfo = document.createElement('div');
            summaryInfo.className = 'completion-summary';
            summaryInfo.innerHTML = `
                <div class="completion-info">
                    <h4>Your Environment Summary</h4>
                    <div class="summary-grid">
                        <div class="summary-item">
                            <span class="icon">🗄️</span>
                            <span class="label">Database:</span>
                            <span class="value">${data.database || 'Ready'}</span>
                        </div>
                        <div class="summary-item">
                            <span class="icon">📦</span>
                            <span class="label">Modules:</span>
                            <span class="value">${data.modules_total || '434k+'} installed</span>
                        </div>
                        <div class="summary-item">
                            <span class="icon">${hasCodeServer ? '🖥️' : '💻'}</span>
                            <span class="label">IDE:</span>
                            <span class="value">${hasCodeServer ? 'Personal' : 'Shared'} Code Server</span>
                        </div>
                        <div class="summary-item">
                            <span class="icon">💬</span>
                            <span class="label">AI Assistant:</span>
                            <span class="value">${hasLibreChatAutoLogin ? 'Auto-login ready' : 'Manual login required'}</span>
                        </div>
                        <div class="summary-item">
                            <span class="icon">📁</span>
                            <span class="label">Workspace:</span>
                            <span class="value">${data.workspace || '/workspace'}</span>
                        </div>
                    </div>
                    <div class="next-steps">
                        <p><strong>Next:</strong> ${hasLibreChatAutoLogin 
                            ? 'Navigate to Code Server or click "💬 AI Assistant" - no login needed!' 
                            : 'Navigate to Code Server to start developing!'}</p>
                        ${hasLibreChatAutoLogin 
                            ? '<p class="ai-hint">💡 <strong>Tip:</strong> Your AI Assistant is ready with auto-login - just click the chat icon!</p>' 
                            : ''}
                    </div>
                </div>
            `;
            detailsContainer.appendChild(summaryInfo);
        }
    }

    /**
     * BLOCK: PHASE 2 Enhanced notification display with comprehensive DOM safety
     * METHODS: showNotification()
     * LOCATION: Lines 205-340
     */
    showNotification({ id, type = 'info', title, message, persistent = false, autoClose = null, progress = null, expandable = false, steps = null }) {
        if (!this.container) {
            console.error('Cannot show notification: container not initialized');
            return null;
        }

        if (!id || !message) {
            console.error('Cannot show notification: id and message are required');
            return null;
        }

        try {
            const notification = document.createElement('div');
            notification.className = `notification ${type}`;
            notification.id = `notification-${id}`;
            
            notification.style.cssText = '';
            
            let expandHint = '';
            let expandedContent = '';
            let collapseBtn = '';
            
            if (expandable) {
                expandHint = '<div class="expand-hint">Click here for full process details...</div>';
                collapseBtn = `<button class="collapse-btn" onclick="window.provisioningNotifications && window.provisioningNotifications.collapseNotification && window.provisioningNotifications.collapseNotification('${id}')" title="Collapse">−</button>`;

                let stepsHtml = '';
                if (steps && Array.isArray(steps)) {
                    stepsHtml = steps.map(step => {
                        if (!step || !step.id || !step.text) return '';

                        const statusIcon = step.status === 'completed' ? '✓' : 
                                         step.status === 'in-progress' ? '🔄' : 
                                         step.status === 'error' ? '✗' : '○';

                        const statusText = step.status === 'completed' ? 'Completed' : 
                                          step.status === 'in-progress' ? 'In Progress' : 
                                          step.status === 'error' ? 'Error' : 'Pending';

                        return `
                            <div class="step" id="step-${step.id}" data-status="${step.status}" data-step-id="${step.id}">
                                <span class="step-icon ${step.status}" data-step-icon="${step.id}">${statusIcon}</span>
                                <span class="step-text">${this.escapeHtml(step.text)}</span>
                                <span class="step-status" data-step-status="${step.id}">${statusText}</span>
                            </div>
                        `;
                    }).join('');
                }

                expandedContent = `
                    <div class="notification-details" style="display: none;">
                        <div class="steps-container">
                            ${stepsHtml}
                        </div>
                        <div class="audit-log">
                            <h4>Process Log:</h4>
                            <div class="audit-entries" id="audit-${id}">
                                <!-- Log entries will be added here -->
                            </div>
                        </div>
                    </div>
                `;
            }

            let progressBar = '';
            if (progress !== null) {
                const safeProgress = Math.max(0, Math.min(100, progress));
                progressBar = `
                    <div class="progress-container">
                        <div class="progress-bar" data-progress-bar="${id}" style="width: ${safeProgress}%"></div>
                        <div class="progress-text" data-progress-text="${id}">${safeProgress}%</div>
                    </div>
                `;
            }

            notification.innerHTML = `
                <div class="notification-header" ${expandable ? `onclick="window.provisioningNotifications && window.provisioningNotifications.toggleNotification && window.provisioningNotifications.toggleNotification('${id}')"` : ''}>
                    <div class="notification-icon">${this.getNotificationIcon(type)}</div>
                    <div class="notification-content">
                        <div class="notification-title">${this.escapeHtml(title)}</div>
                        <div class="notification-message">${this.escapeHtml(message)}</div>
                        ${progressBar}
                        ${expandHint}
                    </div>
                    ${collapseBtn}
                </div>
                ${expandedContent}
            `;

            if (expandable) {
                notification.addEventListener('click', (e) => {
                    try {
                        if (!e.target.closest('.notification-close') && 
                            !e.target.closest('.collapse-btn') && 
                            !notification.classList.contains('expanded')) {
                            this.expandNotification(id);
                        }
                    } catch (error) {
                        console.error('Error in notification click handler:', error);
                    }
                });
            }

            this.notifications.set(id, {
                element: notification,
                type,
                title,
                message,
                persistent,
                autoClose,
                progress,
                expandable,
                steps,
                createdAt: Date.now()
            });

            this.container.appendChild(notification);
            
            notification.offsetHeight;
            requestAnimationFrame(() => {
                notification.classList.add('show');
            });

            if (autoClose && !persistent) {
                setTimeout(() => {
                    this.hideNotification(id);
                }, autoClose);
            }

            if (expandable) {
                this.updateAuditLogDisplay(id);
            }

            console.log(`Notification shown: ${id}`);
            return notification;

        } catch (error) {
            console.error('Error creating notification:', error);
            return null;
        }
    }

    /**
     * BLOCK: PHASE 2 Improved utility methods from backup
     * METHODS: escapeHtml(), expandNotification(), updateAuditLogDisplay()
     * LOCATION: Lines 345-390
     */
    escapeHtml(text) {
        if (typeof text !== 'string') return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    expandNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (notification && notification.element) {
                notification.element.classList.add('expanded');
                const detailsElement = notification.element.querySelector('.notification-details');
                if (detailsElement) {
                    detailsElement.style.display = 'block';
                }
                this.updateAuditLogDisplay(id);
            }
        } catch (error) {
            console.error('Error expanding notification:', error);
        }
    }

    updateAuditLogDisplay(id) {
        if (!id) return;

        try {
            const logContainer = document.getElementById(`audit-${id}`);
            if (!logContainer) return;

            const recentLogs = this.auditLog.slice(-20);
            logContainer.innerHTML = recentLogs.map(entry => {
                if (!entry || !entry.level || !entry.message) return '';
                
                return `
                    <div class="audit-entry ${entry.level}">
                        <span class="audit-timestamp">[${this.escapeHtml(entry.timestamp || '')}]</span>
                        <span class="audit-message">${this.escapeHtml(entry.message)}</span>
                    </div>
                `;
            }).join('');

            logContainer.scrollTop = logContainer.scrollHeight;
        } catch (error) {
            console.error('Error updating audit log display:', error);
        }
    }

    /**
     * BLOCK: Update step status safely
     * METHODS: updateStepStatus()
     * LOCATION: Lines 395-425
     */
    updateStepStatus(stepId, status, statusText = null) {
        try {
            const stepElement = document.getElementById(`step-${stepId}`);
            if (!stepElement) {
                console.warn(`Step element not found: step-${stepId}`);
                return false;
            }

            // Update status attribute
            stepElement.setAttribute('data-status', status);

            // Update icon
            const iconElement = stepElement.querySelector('.step-icon');
            if (iconElement) {
                const statusIcon = status === 'completed' ? '✓' : 
                                 status === 'in-progress' ? '🔄' : 
                                 status === 'error' ? '✗' : '○';
                iconElement.textContent = statusIcon;
            }

            // Update status text
            const statusElement = stepElement.querySelector('.step-status');
            if (statusElement) {
                const defaultStatusText = status === 'completed' ? 'Completed' : 
                                        status === 'in-progress' ? 'In Progress' : 
                                        status === 'error' ? 'Error' : 'Pending';
                statusElement.textContent = statusText || defaultStatusText;
            }

            console.log(`Step status updated: ${stepId} -> ${status}`);
            return true;

        } catch (error) {
            console.error('Error updating step status:', error);
            return false;
        }
    }

    /**
     * BLOCK: Update progress safely
     * METHODS: updateProgress()
     * LOCATION: Lines 430-460
     */
    updateProgress(percentage) {
        try {
            if (!this.currentProvisioningId) return false;

            const notification = this.notifications.get(this.currentProvisioningId);
            if (!notification) return false;

            const progressBar = notification.element.querySelector('.progress-bar');
            const progressText = notification.element.querySelector('.progress-text');

            if (progressBar) {
                progressBar.style.width = `${percentage}%`;
            }

            if (progressText) {
                progressText.textContent = `${percentage}%`;
            }

            // Update stored progress
            notification.progress = percentage;

            console.log(`Progress updated: ${percentage}%`);
            return true;

        } catch (error) {
            console.error('Error updating progress:', error);
            return false;
        }
    }

    /**
     * BLOCK: Toggle notification expansion safely
     * METHODS: toggleNotification()
     * LOCATION: Lines 465-485
     */
    toggleNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (!notification || !notification.expandable) return false;

            const detailsElement = notification.element.querySelector('.notification-details');
            if (!detailsElement) return false;

            const isHidden = detailsElement.style.display === 'none';
            detailsElement.style.display = isHidden ? 'block' : 'none';

            console.log(`Notification ${isHidden ? 'expanded' : 'collapsed'}: ${id}`);
            return true;

        } catch (error) {
            console.error('Error toggling notification:', error);
            return false;
        }
    }

    /**
     * BLOCK: Collapse notification safely
     * METHODS: collapseNotification()
     * LOCATION: Lines 490-510
     */
    collapseNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (!notification) return false;

            const detailsElement = notification.element.querySelector('.notification-details');
            if (detailsElement) {
                detailsElement.style.display = 'none';
            }

            console.log(`Notification collapsed: ${id}`);
            return true;

        } catch (error) {
            console.error('Error collapsing notification:', error);
            return false;
        }
    }

    /**
     * BLOCK: Update notification safely
     * METHODS: updateNotification()
     * LOCATION: Lines 515-550
     */
    updateNotification(id, updates) {
        try {
            const notification = this.notifications.get(id);
            if (!notification) {
                console.warn(`Notification not found for update: ${id}`);
                return false;
            }

            // Update stored data
            Object.assign(notification, updates);

            // Update DOM elements
            if (updates.title) {
                const titleElement = notification.element.querySelector('.notification-title');
                if (titleElement) titleElement.textContent = updates.title;
            }

            if (updates.message) {
                const messageElement = notification.element.querySelector('.notification-message');
                if (messageElement) messageElement.textContent = updates.message;
            }

            if (updates.type) {
                notification.element.className = `notification ${updates.type}`;
            }

            if (updates.progress !== undefined) {
                this.updateProgress(updates.progress);
            }

            console.log(`Notification updated: ${id}`);
            return true;

        } catch (error) {
            console.error('Error updating notification:', error);
            return false;
        }
    }

    /**
     * BLOCK: Hide notification safely
     * METHODS: hideNotification()
     * LOCATION: Lines 555-580
     */
    hideNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (!notification) return false;

            // Remove from DOM
            if (notification.element && notification.element.parentNode) {
                notification.element.parentNode.removeChild(notification.element);
            }

            // Remove from map
            this.notifications.delete(id);

            console.log(`Notification hidden: ${id}`);
            return true;

        } catch (error) {
            console.error('Error hiding notification:', error);
            return false;
        }
    }

    /**
     * BLOCK: Add audit log entry safely
     * METHODS: addToAuditLog()
     * LOCATION: Lines 585-620
     */
    addToAuditLog(level, message) {
        try {
            const timestamp = new Date().toLocaleTimeString();
            const logEntry = {
                timestamp,
                level,
                message
            };

            this.auditLog.push(logEntry);

            // Update UI if current notification has audit log
            if (this.currentProvisioningId) {
                const auditContainer = document.getElementById(`audit-${this.currentProvisioningId}`);
                if (auditContainer) {
                    const entryElement = document.createElement('div');
                    entryElement.className = `audit-entry ${level}`;
                    entryElement.innerHTML = `
                        <span class="audit-timestamp">${timestamp}</span>
                        <span class="audit-message">${message}</span>
                    `;
                    auditContainer.appendChild(entryElement);
                    auditContainer.scrollTop = auditContainer.scrollHeight;
                }
            }

            console.log(`Audit log: [${level.toUpperCase()}] ${message}`);

        } catch (error) {
            console.error('Error adding to audit log:', error);
        }
    }

    /**
     * BLOCK: Get notification icon safely
     * METHODS: getNotificationIcon()
     * LOCATION: Lines 625-635
     */
    getNotificationIcon(type) {
        const icons = {
            info: 'ℹ️',
            success: '✅',
            warning: '⚠️',
            error: '❌'
        };
        return icons[type] || icons.info;
    }

    /**
     * BLOCK: Clear all notifications safely
     * METHODS: clearAllNotifications()
     * LOCATION: Lines 640-655
     */
    clearAllNotifications() {
        try {
            // Hide all notifications
            Array.from(this.notifications.keys()).forEach(id => {
                this.removeNotification(id);
            });
            
            this.cleanup();
        } catch (error) {
            console.error('Error clearing notifications:', error);
        }
    }

    /**
     * BLOCK: Remove notification
     * METHODS: removeNotification()
     * LOCATION: Lines 660-670
     */
    removeNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (notification && notification.element && notification.element.parentNode) {
                notification.element.parentNode.removeChild(notification.element);
            }
            this.notifications.delete(id);
        } catch (error) {
            console.error('Error removing notification:', error);
        }
    }

    /**
     * BLOCK: Comprehensive cleanup method
     * METHODS: cleanup()
     * LOCATION: Lines 675-695
     */
    cleanup() {
        try {
            if (this.eventSource) {
                this.eventSource.close();
                this.eventSource = null;
            }

            this.notifications.clear();
            this.auditLog = [];
            this.currentProvisioningId = null;
            this.reconnectAttempts = 0;
            this.reconnectDelay = 2000;
        } catch (error) {
            console.error('Error during cleanup:', error);
        }
    }

    /**
     * BLOCK: Enhanced destroy method with complete cleanup
     * METHODS: destroy()
     * LOCATION: Lines 700-715
     */
    destroy() {
        try {
            this.clearAllNotifications();
            this.cleanup();
            this.isInitialized = false;
            console.log('ProvisioningNotifications destroyed');
        } catch (error) {
            console.error('Error destroying ProvisioningNotifications:', error);
        }
    }
}

	/**
	 * BLOCK: Enhanced global instance management
	 * LOCATION: Lines 720-735
	 */
	if (typeof module !== 'undefined' && module.exports) {
		module.exports = ProvisioningNotifications;
	} else {
		// Export class to global scope
		window.ProvisioningNotifications = ProvisioningNotifications;
		
		// Create global instance with error handling
		try {
			window.provisioningNotifications = new ProvisioningNotifications();
		} catch (error) {
			console.error('Failed to create global ProvisioningNotifications instance:', error);
		}
	}