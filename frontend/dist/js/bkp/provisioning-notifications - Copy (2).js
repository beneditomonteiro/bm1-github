/**
 * BM1 AI CodeCopilot - Enhanced Provisioning Notifications System
 * 
 * Handles real-time provisioning progress notifications with EventSource streaming,
 * dynamic module counting, comprehensive user feedback during environment setup,
 * and personal code server provisioning tracking.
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
     * ✅ FIXED: Enhanced initialization with comprehensive error handling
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
            this.injectEnhancedCSS(); // ✅ NEW: Inject enhanced CSS for code server features
            this.isInitialized = true;
            console.log('✅ ProvisioningNotifications system initialized');
            return true;
        } catch (error) {
            console.error('Failed to initialize ProvisioningNotifications:', error);
            return false;
        }
    }

    /**
     * ✅ FIXED: Enhanced notification system initialization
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

        // ✅ FIXED: Add cleanup on page unload
        window.addEventListener('beforeunload', () => {
            this.cleanup();
        });

        console.log('🔔 Provisioning notification system ready');
    }

    /**
     * ✅ ENHANCED: Inject CSS styles for code server features
     */
    injectEnhancedCSS() {
        if (document.querySelector('#enhanced-provisioning-css')) {
            return; // Already injected
        }

        const enhancedCSS = `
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
     * ✅ FIXED: Enhanced provisioning monitoring with validation
     */
    startProvisioningMonitoring(userData) {
        if (!userData || !userData.email) {
            console.error('Invalid user data provided for provisioning monitoring');
            return;
        }

        const userEmail = userData.email;
        this.currentProvisioningId = `provisioning-${userEmail}`;
        
        // ✅ ENHANCED: Create notification with code server integration
        this.showNotification({
            id: this.currentProvisioningId,
            type: 'info',
            title: '🚀 Setting Up Your Complete Development Environment',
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
                { id: 'code-server', text: 'Personal Code Server Setup', status: 'pending' }, // ✅ NEW STEP
                { id: 'integration', text: 'Service Integration', status: 'pending' },
				// 🤖 ADD THIS LIBRECHAT STEP
				{ id: 'librechat', text: 'Creating AI Assistant auto-login', status: 'pending' },
				{ id: 'completion', text: 'Finalizing your environment', status: 'pending' }
            ]
        });

        this.addToAuditLog('info', 'Enhanced provisioning started for user: ' + userEmail);
        
        // Start event stream
        this.startEventStream(userEmail);

    }

    /**
     * ✅ FIXED: Enhanced EventSource with reconnection logic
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
                console.log('✅ Connected to provisioning event stream');
                this.addToAuditLog('info', 'Connected to real-time provisioning stream');
                this.reconnectAttempts = 0; // Reset on successful connection
            };

            this.eventSource.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    console.log('📨 Received event:', data.type, data);

                    // Enhanced: Handle all event types including code server events
                    const relevantEvents = [
                        'provisioning_started',
                        'database_created',                 // Database step
                        'foundation_installing',            // Foundation step starts
                        'foundation_complete',              // Foundation step completes
                        'admin_verification_started',       // Admin verification starts
                        'admin_verification_success',       // Admin verification succeeds
                        'admin_verification_failed',        // Admin verification fails (terminal)
                        'New user_created',                 // User creation completes
                        'Core modules_installing',          // Core/Enterprise modules
                        'Core modules_completed',           // Core/Enterprise modules
                        'Enterprise modules_installing',    // Enterprise modules
                        'Enterprise modules_completed',     // Enterprise modules
                        // ✅ NEW: Code server events
                        'code_server_provisioning_started',
                        'code_server_container_created',
                        'code_server_health_check',
                        'code_server_ready',
                        'code_server_already_exists',
                        'code_server_error',
                        'provisioning_complete',            // Final completion
                        'librechat_session_creating',       // LibreChat session creation starts
						'librechat_session_created',        // LibreChat session creation success
						'librechat_session_failed',         // LibreChat session creation failed
						'provisioning_error',               // Errors
                        'heartbeat'                         // Connection maintenance
                    ];

                    // Process relevant events for this user
                    if (relevantEvents.includes(data.type) && 
                        (data.user_email === userEmail || !data.user_email)) {
                        this.handleProvisioningEvent(data);
                    }

                    // Handle completion/error events
                    if ((data.type === 'provisioning_complete' || 
                         data.type === 'provisioning_completed' || 
                         data.type === 'provisioning_error') && 
                        (data.user_email === userEmail || !data.user_email)) {
                        this.handleProvisioningEvent(data);
                        setTimeout(() => {
                            console.log('🔒 Closing EventSource after completion');
                            if (this.eventSource) {
                                this.eventSource.close();
                                this.eventSource = null;
                            }
                        }, 1000);
                    }

                } catch (error) {
                    console.error('❌ Failed to parse streaming event:', error, 'Raw data:', event.data);
                }
            };

            this.eventSource.onerror = (error) => {
                console.error('❌ EventSource connection error:', error);
                console.log('EventSource readyState:', this.eventSource ? this.eventSource.readyState : 'null');
                this.addToAuditLog('error', 'Connection to provisioning stream lost');
                
                // ✅ FIXED: Implement reconnection logic
                this.handleEventSourceError(userEmail);
            };

        } catch (error) {
            console.error('Failed to create EventSource:', error);
            this.addToAuditLog('error', 'Failed to establish provisioning stream connection');
        }
    }

    /**
     * ✅ FIXED: Added reconnection logic for EventSource failures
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
     * ✅ ENHANCED: Handle provisioning events including code server events
     */
    handleProvisioningEvent(event) {
        if (!event || !event.type) {
            console.warn('Invalid event received:', event);
            return;
        }

        try {
            console.log(`🔄 Processing event: ${event.type}`, event);

            switch (event.type) {
                case 'provisioning_started':
                    this.updateStepStatus('database', 'in-progress', 'Creating database...');
                    this.updateProgress(15);
                    break;

                case 'database_created':
                    this.updateStepStatus('database', 'completed', '✅ Database ready');
                    this.updateStepStatus('foundation', 'in-progress', 'Installing foundation modules...');
                    this.updateProgress(25);
                    break;

                case 'foundation_installing':
                    this.updateStepStatus('foundation', 'in-progress', 'Installing contact management...');
                    this.updateProgress(30);
                    break;

                case 'foundation_complete':
                    this.updateStepStatus('foundation', 'completed', '✅ Foundation ready');
                    this.updateStepStatus('user-creation', 'in-progress', 'Creating admin user...');
                    this.updateProgress(40);
                    break;

                case 'admin_verification_started':
                    this.updateStepStatus('user-creation', 'in-progress', 'Verifying admin user...');
                    this.updateProgress(45);
                    break;

                case 'admin_verification_success':
                case 'New user_created':
                    this.updateStepStatus('user-creation', 'completed', '✅ Admin user ready');
                    this.updateStepStatus('core-modules', 'in-progress', 'Installing core modules...');
                    this.updateProgress(50);
                    break;

                case 'Core modules_installing':
                    this.updateStepStatus('core-modules', 'in-progress', 'Installing core functionality...');
                    this.updateProgress(55);
                    break;

                case 'Core modules_completed':
                    this.updateStepStatus('core-modules', 'completed', '✅ Core modules ready');
                    this.updateStepStatus('enterprise', 'in-progress', 'Installing enterprise features...');
                    this.updateProgress(60);
                    break;

                case 'Enterprise modules_installing':
                    this.updateStepStatus('enterprise', 'in-progress', 'Installing 434k+ enterprise items...');
                    this.updateProgress(65);
                    break;

                case 'Enterprise modules_completed':
                    this.updateStepStatus('enterprise', 'completed', '✅ Enterprise modules ready');
                    this.updateStepStatus('code-server', 'in-progress', 'Setting up personal development environment...');
                    this.updateProgress(70);
                    break;

                // ✅ NEW: Code server event handling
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
                    this.updateStepStatus('code-server', 'completed', '✅ Personal IDE ready');
                    this.updateStepStatus('integration', 'in-progress', 'Integrating services...');
                    this.updateProgress(90);
                    this.handleCodeServerEvents(event);
                    break;

                case 'code_server_already_exists':
                    this.updateStepStatus('code-server', 'completed', '✅ Using existing code server');
                    this.updateStepStatus('integration', 'in-progress', 'Integrating services...');
                    this.updateProgress(85);
                    this.handleCodeServerEvents(event);
                    break;

                case 'code_server_error':
                    this.updateStepStatus('code-server', 'error', `❌ ${event.error}`);
                    this.updateStepStatus('integration', 'in-progress', 'Continuing with shared environment...');
                    this.updateProgress(85);
                    this.handleCodeServerEvents(event);
                    break;
				
                // 🤖 ADD LIBRECHAT CASES HERE (BEFORE provisioning_complete)
				case 'librechat_session_creating':
					this.updateStepStatus('librechat', 'in-progress', '🤖 Creating AI Assistant auto-login...');
					this.updateProgress(88);
					this.addToAuditLog('info', 'LibreChat: Creating auto-login session');
					break;

				case 'librechat_session_created':
					this.updateStepStatus('librechat', 'completed', '✅ AI Assistant auto-login ready');
					this.updateProgress(92);
					this.addToAuditLog('success', 'LibreChat: Auto-login session created successfully');
					break;

				case 'librechat_session_failed':
					this.updateStepStatus('librechat', 'error', '⚠️ AI Assistant requires manual login');
					this.updateProgress(92);
					this.addToAuditLog('warning', 'LibreChat: Auto-login setup failed - manual login required');
					break;

				case 'provisioning_complete':
				case 'provisioning_completed':
					this.updateStepStatus('integration', 'completed', '✅ All services integrated');
					this.updateProgress(100);
					
					// Enhanced completion handling with LibreChat integration
					const hasCodeServer = event.code_server && event.code_server !== 'shared';
					const hasLibreChatAutoLogin = event.librechat_auto_login === true;
					
					// Dynamic completion message based on services available
					let completionMessage;
					if (hasCodeServer && hasLibreChatAutoLogin) {
						completionMessage = '🎉 Complete development environment ready with personal code server and AI Assistant auto-login!';
					} else if (hasCodeServer) {
						completionMessage = '🎉 Complete development environment ready with personal code server!';
					} else if (hasLibreChatAutoLogin) {
						completionMessage = '🎉 Development environment ready with AI Assistant auto-login!';
					} else {
						completionMessage = '🎉 Development environment ready!';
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
							titleElement.innerHTML = '✅ BM1 AI CodeCopilot Ready';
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
									title: '💬 AI Assistant Ready',
									message: 'Click "💬 AI Assistant" - no login required! Your session is already created.',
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
                        message: `❌ Error: ${event.error || 'Unknown error occurred'}`,
                        type: 'error',
                        title: '❌ Setup Failed'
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
     * ✅ NEW: Handle code server specific events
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
     * ✅ NEW: Add code server access information to notification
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
                    <h4>🖥️ Personal Development Environment Ready</h4>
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
		 * ✅ ENHANCED: Add completion summary with LibreChat auto-login info
		 */
		addCompletionSummary(data, hasCodeServer, hasLibreChatAutoLogin) { // 🤖 ADD third parameter
			const notification = this.notifications.get(this.currentProvisioningId);
			if (!notification) return;
			const detailsContainer = notification.element.querySelector('.notification-details');
			if (detailsContainer) {
				const summaryInfo = document.createElement('div');
				summaryInfo.className = 'completion-summary';
				summaryInfo.innerHTML = `
					<div class="completion-info">
						<h4>🎯 Your Environment Summary</h4>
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
	 * ✅ CLEAN: Enhanced notification display with proper CSS styling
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
			
			// ✅ CLEAR: Remove any debug inline styles  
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
								<span class="step-text">${this.escapeHtml ? this.escapeHtml(step.text) : step.text}</span>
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
						<div class="notification-title">${this.escapeHtml ? this.escapeHtml(title) : title}</div>
						<div class="notification-message">${this.escapeHtml ? this.escapeHtml(message) : message}</div>
						${progressBar}
						${expandHint}
					</div>
					${collapseBtn}
				</div>
				${expandedContent}
			`;

			// ✅ ENHANCED: Add click handler for expandable notifications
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

			// Store notification data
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

			// Add to container
			this.container.appendChild(notification);
			
			// ✅ RELIABLE: Force reflow then animate
			notification.offsetHeight; // Force reflow
			requestAnimationFrame(() => {
				notification.classList.add('show');
			});

			// Auto-close if specified
			if (autoClose && !persistent) {
				setTimeout(() => {
					this.hideNotification(id);
				}, autoClose);
			}

			// Update audit log for expandable notifications
			if (expandable) {
				this.updateAuditLogDisplay(id);
			}

			console.log(`📢 Notification shown: ${id}`);
			return notification;

		} catch (error) {
			console.error('Error creating notification:', error);
			return null;
		}
	}

    /**
	 * ✅ UTILITY: Clear debug styling from all notifications
	 */
	clearDebugStyles() {
		document.querySelectorAll('.notification').forEach(notification => {
			// Remove all inline styles applied via console
			notification.style.cssText = '';
			
			// Ensure proper classes are applied
			if (!notification.classList.contains('show')) {
				notification.classList.add('show');
			}
		});
		console.log('🧹 Debug styles cleared from all notifications');
	}


	/**
	 * ✅ REQUIRED: Safe HTML escaping method (from backup)
	 */
	escapeHtml(text) {
		if (typeof text !== 'string') return '';
		const div = document.createElement('div');
		div.textContent = text;
		return div.innerHTML;
	}

	/**
	 * ✅ REQUIRED: Enhanced notification expansion (from backup)
	 */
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

	/**
	 * ✅ REQUIRED: Enhanced audit log display (from backup)
	 */
	updateAuditLogDisplay(id) {
		if (!id) return;

		try {
			const logContainer = document.getElementById(`audit-${id}`);
			if (!logContainer) return;

			const recentLogs = this.auditLog.slice(-20);
			logContainer.innerHTML = recentLogs.map(entry => {
				if (!entry || !entry.type || !entry.message) return '';
				
				return `
					<div class="log-entry ${entry.type}">
						<span class="log-time">[${this.escapeHtml(entry.timestamp || '')}]</span>
						<span class="log-message">${this.escapeHtml(entry.message)}</span>
					</div>
				`;
			}).join('');

			// Auto-scroll to bottom
			logContainer.scrollTop = logContainer.scrollHeight;
		} catch (error) {
			console.error('Error updating audit log display:', error);
		}
	}

    /**
     * ✅ FIXED: Update step status safely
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

            console.log(`✅ Step status updated: ${stepId} -> ${status}`);
            return true;

        } catch (error) {
            console.error('Error updating step status:', error);
            return false;
        }
    }

    /**
     * ✅ FIXED: Update progress safely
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

            console.log(`📊 Progress updated: ${percentage}%`);
            return true;

        } catch (error) {
            console.error('Error updating progress:', error);
            return false;
        }
    }

    /**
     * ✅ FIXED: Toggle notification expansion safely
     */
    toggleNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (!notification || !notification.expandable) return false;

            const detailsElement = notification.element.querySelector('.notification-details');
            if (!detailsElement) return false;

            const isHidden = detailsElement.style.display === 'none';
            detailsElement.style.display = isHidden ? 'block' : 'none';

            console.log(`🔄 Notification ${isHidden ? 'expanded' : 'collapsed'}: ${id}`);
            return true;

        } catch (error) {
            console.error('Error toggling notification:', error);
            return false;
        }
    }

    /**
     * ✅ FIXED: Collapse notification safely
     */
    collapseNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (!notification) return false;

            const detailsElement = notification.element.querySelector('.notification-details');
            if (detailsElement) {
                detailsElement.style.display = 'none';
            }

            console.log(`📤 Notification collapsed: ${id}`);
            return true;

        } catch (error) {
            console.error('Error collapsing notification:', error);
            return false;
        }
    }

    /**
     * ✅ FIXED: Update notification safely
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

            console.log(`🔄 Notification updated: ${id}`);
            return true;

        } catch (error) {
            console.error('Error updating notification:', error);
            return false;
        }
    }

    /**
     * ✅ FIXED: Hide notification safely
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

            console.log(`🗑️ Notification hidden: ${id}`);
            return true;

        } catch (error) {
            console.error('Error hiding notification:', error);
            return false;
        }
    }

    /**
     * ✅ FIXED: Add audit log entry safely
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

            console.log(`📝 Audit log: [${level.toUpperCase()}] ${message}`);

        } catch (error) {
            console.error('Error adding to audit log:', error);
        }
    }

    /**
     * ✅ FIXED: Get notification icon safely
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
     * ✅ FIXED: Clear all notifications safely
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
     * ✅ FIXED: Remove notification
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
     * ✅ FIXED: Comprehensive cleanup method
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
     * ✅ FIXED: Enhanced destroy method with complete cleanup
     */
    destroy() {
        try {
            this.clearAllNotifications();
            this.cleanup();
            this.isInitialized = false;
            console.log('🗑️ ProvisioningNotifications destroyed');
        } catch (error) {
            console.error('Error destroying ProvisioningNotifications:', error);
        }
    }
}

// ✅ FIXED: Enhanced global instance management
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ProvisioningNotifications;
} else {
    // Export class to global scope
    window.ProvisioningNotifications = ProvisioningNotifications;
    
    // ✅ FIXED: Create global instance with error handling
    try {
        window.provisioningNotifications = new ProvisioningNotifications();
    } catch (error) {
        console.error('Failed to create global ProvisioningNotifications instance:', error);
    }
}