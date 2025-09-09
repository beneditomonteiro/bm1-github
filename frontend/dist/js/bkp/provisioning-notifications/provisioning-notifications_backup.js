/**
 * BM1 AI CodeCopilot - Provisioning Notifications System
 * 
 * Handles real-time provisioning progress notifications with EventSource streaming,
 * dynamic module counting, and comprehensive user feedback during environment setup.
 * 
 * Features:
 * - Real-time EventSource integration
 * - Dynamic module counting and statistics  
 * - Expandable notification details
 * - Phase-based progress tracking
 * - Audit logging and process monitoring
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
     * ✅ FIXED: Enhanced provisioning monitoring with validation
     */
    startProvisioningMonitoring(userData) {
        if (!userData || !userData.email) {
            console.error('Invalid user data provided for provisioning monitoring');
            return;
        }

        const userEmail = userData.email;
        this.currentProvisioningId = `provisioning-${userEmail}`;
        
        // Create initial notification
        this.showNotification({
            id: this.currentProvisioningId,
            type: 'info',
            title: '🚀 Setting Up Your Environment',
            message: 'Creating your personal workspace...',
            persistent: true,
            progress: 10,
            expandable: true,
            steps: [
                { id: 'database', text: 'Database Creation', status: 'in-progress' },
				{ id: 'foundation', text: 'Foundation Setup (Contacts)', status: 'pending' },
				{ id: 'user-creation', text: 'Admin User Creation', status: 'pending' },
                { id: 'core-modules', text: 'Core Modules Installation', status: 'pending' },
                { id: 'enterprise', text: 'Enterprise Modules', status: 'pending' }
                
            ]
        });

        this.addToAuditLog('info', 'Provisioning started for user: ' + userEmail);
        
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

                    // Enhanced: Handle all event types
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
					  'provisioning_complete',            // Final completion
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
            this.addToAuditLog('error', 'Unable to maintain connection to provisioning stream');
        }
    }

    /**
     * ✅ FIXED: Enhanced event handling with better error checking
     */
    handleProvisioningEvent(event) {
        if (!event || !event.type) {
            console.warn('Invalid event received:', event);
            return;
        }

        try {
            switch (event.type) {
                // Admin verification handlers
                case 'admin_verification_started':
                    this.updateNotification(this.currentProvisioningId, {
                        message: '🔍 Verifying admin user readiness...',
                        progress: 18,
                    });
                    this.addToAuditLog('info', 'Starting comprehensive admin user verification');
                    break;
                    
                case 'admin_verification_success':
                    this.updateNotification(this.currentProvisioningId, {
                        message: '✅ Admin user verification successful',
                        progress: 23,
                    });
                    this.addToAuditLog('success', `Admin user verified with ${event.group_count || 'multiple'} groups and permissions`);
                    break;
                    
                case 'admin_verification_retry':
                    this.updateNotification(this.currentProvisioningId, {
                        message: `⏳ Admin verification retry ${event.attempt || 'N/A'}/${event.max_attempts || 'N/A'}...`,
                        progress: 19,
                    });
                    this.addToAuditLog('info', `Admin verification attempt ${event.attempt}: waiting for admin user readiness`);
                    break;
                    
                case 'admin_verification_error':
                    this.updateNotification(this.currentProvisioningId, {
                        message: '⚠️ Admin verification error, retrying...',
                        progress: 19,
                    });
                    this.addToAuditLog('warning', `Admin verification error: ${event.error || 'Database connection issue'}`);
                    break;
                    
                case 'admin_verification_failed':
                    this.updateNotification(this.currentProvisioningId, {
                        message: '❌ Admin user verification failed after maximum attempts',
                        type: 'error',
                        title: '❌ Admin Verification Failed'
                    });
                    this.addToAuditLog('error', 'Admin user verification failed - provisioning cannot continue');
                    break;

                // Phase 1 handlers
				case 'database_created':
                    this.updateNotification(this.currentProvisioningId, {
                        message: '🗄️ Database created successfully',
                        progress: 12,
                        updateStep: { id: 'database', status: 'completed' },
                        nextStep: { id: 'foundation', status: 'in-progress' } // ✅ CHANGE THIS LINE
                    });
                    this.addToAuditLog('success', 'PostgreSQL database and role created');
                    break;
				
				
                case 'foundation_installing':
                    this.updateNotification(this.currentProvisioningId, {
                        message: '🔧 Installing foundation modules...',
                        progress: 15,
                        updateStep: { id: 'database', status: 'completed' },
                        nextStep: { id: 'foundation', status: 'in-progress' } // ✅ FIXED: Go to foundation step
                    });
                    this.addToAuditLog('info', 'Installing contacts and foundation modules');
                    break;
                    
                case 'foundation_complete':
					this.updateNotification(this.currentProvisioningId, {
						message: '✅ Foundation modules installed, creating admin user...',  // ✅ UPDATE MESSAGE
						progress: 25,  // ✅ UPDATE PROGRESS
						updateStep: { id: 'foundation', status: 'completed' },     // ✅ ADD THIS LINE
						nextStep: { id: 'user-creation', status: 'in-progress' }   // ✅ ADD THIS LINE
					});
					this.addToAuditLog('success', 'Foundation modules installed successfully');
					break;
                    
                case 'admin_user_verified':
                    this.updateNotification(this.currentProvisioningId, {
                        message: '👤 Admin user verified successfully',
                        progress: 22,
                    });
                    this.addToAuditLog('success', 'Admin user verification completed');
                    break;
                    
                case 'foundation_modules_completed':
                    this.updateNotification(this.currentProvisioningId, {
                        message: '🎯 Foundation setup complete',
                        progress: 25,
                    });
                    this.addToAuditLog('success', 'Basic modules installation finished');
                    break;

               
                case 'modules_installing':
                    const progress = event.moduleType === 'core' ? 50 : 75;
                    const stepId = event.moduleType === 'core' ? 'core-modules' : 'enterprise';
                    this.updateNotification(this.currentProvisioningId, {
                        message: `⚙️ Installing ${event.moduleType} modules...`,
                        progress: progress,
                        updateStep: { id: stepId, status: 'in-progress' }
                    });
                    this.addToAuditLog('info', `Installing ${event.moduleType} modules`);
                    break;
                
                case 'modules_completed':
                    const completedProgress = event.moduleType === 'core' ? 60 : 85;
                    const completedStepId = event.moduleType === 'core' ? 'core-modules' : 'enterprise';
                    const nextStepId = event.moduleType === 'core' ? 'enterprise' : 'user-creation';
                    
                    // Enhanced: Show module count if available
                    let moduleMessage = `✅ ${event.moduleType} modules installed`;
                    if (event.modules_installed) {
                        moduleMessage += ` (${event.modules_installed} modules)`;
                    }
                    if (event.ce_modules && event.enterprise_modules) {
                        moduleMessage += ` - ${event.ce_modules} CE + ${event.enterprise_modules} Enterprise`;
                    }
                    
                    this.updateNotification(this.currentProvisioningId, {
                        message: moduleMessage,
                        progress: completedProgress,
                        updateStep: { id: completedStepId, status: 'completed' },
                        nextStep: { id: nextStepId, status: 'in-progress' }
                    });
                    this.addToAuditLog('success', `${event.moduleType} modules installation completed`);
                    break;
                
                case 'user_created':
					this.updateNotification(this.currentProvisioningId, {
						message: '👤 Admin user created successfully',
						progress: 40,
						updateStep: { id: 'user-creation', status: 'completed' },
						nextStep: { id: 'core-modules', status: 'in-progress' }  // ✅ FIXED: Then core modules
					});
					this.addToAuditLog('success', 'Admin user created with full permissions');
					break;
                
                case 'provisioning_complete':
                case 'provisioning_completed':
                    // Enhanced: Show final module count if available
                    let completeMessage = '✅ Environment ready!';
                    if (event.total_modules) {
                        completeMessage = `🎉 Ready! ${event.total_modules} modules deployed`;
                        if (event.ce_modules && event.enterprise_modules) {
                            completeMessage += ` (${event.ce_modules} CE + ${event.enterprise_modules} Enterprise)`;
                        }
                    }
                    
                    this.updateNotification(this.currentProvisioningId, {
                        message: completeMessage,
                        progress: 100,
                        type: 'success',
                        title: '🎉 Setup Complete!'
                    });
                    this.addToAuditLog('success', 'Provisioning completed successfully');
                    
                    // Show final success notification after delay
                    setTimeout(() => {
                        this.removeNotification(this.currentProvisioningId);
                        this.showNotification({
                            id: `complete-${Date.now()}`,
                            type: 'success',
                            title: '🎉 Welcome to BM1 AI CodeCopilot!',
                            message: 'Your development environment is ready. You can now access all services.',
                            autoClose: 8000,
							persistent: false  // ✅ ADD THIS LINE
                        });
                    }, 3000);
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
	 * ✅ FIXED: Enhanced notification display with comprehensive DOM safety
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
			
			let expandHint = '';
			let expandedContent = '';
			let collapseBtn = '';
			
			if (expandable) {
				expandHint = '<div class="expand-hint">Click here for full process details...</div>';
				collapseBtn = `<button class="collapse-btn" onclick="window.provisioningNotifications && window.provisioningNotifications.collapseNotification && window.provisioningNotifications.collapseNotification('${id}')" title="Collapse">−</button>`;

				// ✅ DEBUG LOGGING
				console.log('🔍 DEBUG: Steps array:', steps);
				console.log('🔍 DEBUG: Steps count:', steps ? steps.length : 'null');

				let stepsHtml = '';
				if (steps && Array.isArray(steps)) {
					console.log('🔍 DEBUG: Generating stepsHtml for', steps.length, 'steps');
					stepsHtml = steps.map(step => {
						console.log('🔍 DEBUG: Processing step:', step);
						if (!step || !step.id || !step.text) return '';

						const statusIcon = step.status === 'completed' ? '✓' : 
										 step.status === 'in-progress' ? '🔄' : 
										 step.status === 'error' ? '✗' : '○';

						const statusText = step.status === 'completed' ? 'Completed' : 
										  step.status === 'in-progress' ? 'In Progress' : 
										  step.status === 'error' ? 'Failed' : 'Pending';

						return `
							<div class="process-step" data-step-id="${step.id}">
								<div class="step-icon ${step.status}" data-step-icon="${step.id}">
									${statusIcon}
								</div>
								<div class="step-text">${this.escapeHtml(step.text)}</div>
								<div class="step-status" data-step-status="${step.id}">
									${statusText}
								</div>
							</div>
						`;
					}).join('');
					console.log('🔍 DEBUG: Generated stepsHtml:', stepsHtml);
				}

				expandedContent = `
					<div class="expanded-content">
						<div class="process-steps">
							<h4 style="margin-bottom: 10px; color: #333;">📋 Process Steps:</h4>
							${stepsHtml}
						</div>
						<div>
							<h4 style="margin-bottom: 10px; color: #333;">📊 Detailed Log:</h4>
							<div class="audit-log" id="audit-log-${id}">
								<!-- Log entries will be added here -->
							</div>
						</div>
					</div>
				`;
				console.log('🔍 DEBUG: Final expandedContent:', expandedContent);
			}

			// Build the notification HTML with safety escaping
			let notificationHTML = `
				<div class="notification-header">
					<div class="notification-title">${this.escapeHtml(title || '')}</div>
					${collapseBtn}`;
			
			if (!persistent) {
				notificationHTML += `<button class="notification-close" onclick="window.provisioningNotifications && window.provisioningNotifications.removeNotification && window.provisioningNotifications.removeNotification('${id}')">&times;</button>`;
			}
			
			notificationHTML += `
				</div>
				<div class="notification-message">${this.escapeHtml(message || '')}</div>`;
			
			if (progress !== null && typeof progress === 'number') {
				const spinnerOrCheck = progress < 100 ? '<div class="status-spinner"></div>' : '✅';
				notificationHTML += `
					<div class="notification-progress">
						<div class="notification-progress-bar" data-progress-bar="${id}" style="width: ${Math.max(0, Math.min(100, progress))}%"></div>
					</div>
					<div class="provisioning-status">
						${spinnerOrCheck} 
						<span data-progress-text="${id}">${Math.max(0, Math.min(100, progress))}% complete</span>
					</div>`;
			}
			
			notificationHTML += expandHint + expandedContent;
			
			notification.innerHTML = notificationHTML;

			// ✅ FIXED: Add safe click handler for expansion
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

			this.container.appendChild(notification);
			this.notifications.set(id, { element: notification, steps: steps });

			// Trigger animation
			setTimeout(() => {
				notification.classList.add('show');
			}, 100);

			// Auto-close if specified
			if (autoClose && !persistent && typeof autoClose === 'number') {
				setTimeout(() => {
					this.removeNotification(id);
				}, autoClose);
			}

			// Update audit log
			this.updateAuditLogDisplay(id);

			return id;
		} catch (error) {
			console.error('Error showing notification:', error);
			return null;
		}
	}

	/**
	 * ✅ Destroy method (separate from showNotification)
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

	/**
	 * ✅ Safe HTML escaping method (separate from showNotification)
	 */
	escapeHtml(text) {
		if (typeof text !== 'string') return '';
		const div = document.createElement('div');
		div.textContent = text;
		return div.innerHTML;
	}


    /**
     * ✅ FIXED: Safe HTML escaping to prevent injection
     */
    escapeHtml(text) {
        if (typeof text !== 'string') return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /**
     * ✅ FIXED: Enhanced notification expansion with error handling
     */
    expandNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (notification && notification.element) {
                notification.element.classList.add('expanded');
                this.updateAuditLogDisplay(id);
            }
        } catch (error) {
            console.error('Error expanding notification:', error);
        }
    }

    /**
     * ✅ FIXED: Enhanced notification collapse with error handling
     */
    collapseNotification(id) {
        try {
            const notification = this.notifications.get(id);
            if (notification && notification.element) {
                notification.element.classList.remove('expanded');
            }
        } catch (error) {
            console.error('Error collapsing notification:', error);
        }
    }

    /**
     * ✅ FIXED: Enhanced notification updates with comprehensive validation
     */
    updateNotification(id, updates) {
        if (!id || !updates || typeof updates !== 'object') {
            console.warn('Invalid parameters for updateNotification');
            return;
        }

        try {
            const notification = this.notifications.get(id);
            if (!notification || !notification.element) {
                console.warn(`Notification with id '${id}' not found`);
                return;
            }

            const element = notification.element;

            if (updates.message) {
                const messageEl = element.querySelector('.notification-message');
                if (messageEl) {
                    messageEl.textContent = updates.message;
                }
            }

            if (typeof updates.progress === 'number') {
                const progressBar = element.querySelector(`[data-progress-bar="${id}"]`);
                const progressText = element.querySelector(`[data-progress-text="${id}"]`);
                const safeProgress = Math.max(0, Math.min(100, updates.progress));
                
                if (progressBar) {
                    progressBar.style.width = `${safeProgress}%`;
                }
                if (progressText) {
                    progressText.textContent = `${safeProgress}% complete`;
                }
                
                // Update spinner
                const statusDiv = element.querySelector('.provisioning-status');
                if (statusDiv) {
                    const spinner = safeProgress < 100 ? '<div class="status-spinner"></div>' : '✅';
                    statusDiv.innerHTML = `${spinner} <span data-progress-text="${id}">${safeProgress}% complete</span>`;
                }
            }

            if (updates.type) {
                const expandedClass = element.classList.contains('expanded') ? ' expanded' : '';
                const showClass = element.classList.contains('show') ? ' show' : '';
                element.className = `notification ${updates.type}${showClass}${expandedClass}`;
            }

            if (updates.title) {
                const titleEl = element.querySelector('.notification-title');
                if (titleEl) {
                    titleEl.textContent = updates.title;
                }
            }

            // Update steps
            if (updates.updateStep) {
                this.updateStep(id, updates.updateStep.id, updates.updateStep.status);
            }
            
            if (updates.nextStep) {
                this.updateStep(id, updates.nextStep.id, updates.nextStep.status);
            }
        } catch (error) {
            console.error('Error updating notification:', error);
        }
    }

    /**
     * ✅ FIXED: Enhanced step updates with validation
     */
    updateStep(notificationId, stepId, status) {
        if (!notificationId || !stepId || !status) {
            console.warn('Invalid parameters for updateStep');
            return;
        }

        try {
            const notification = this.notifications.get(notificationId);
            if (!notification || !notification.element) return;

            const stepElement = notification.element.querySelector(`[data-step-id="${stepId}"]`);
            if (!stepElement) return;

            const iconElement = stepElement.querySelector(`[data-step-icon="${stepId}"]`);
            const statusElement = stepElement.querySelector(`[data-step-status="${stepId}"]`);

            if (iconElement) {
                // Update icon and class
                iconElement.className = `step-icon ${status}`;
                iconElement.textContent = status === 'completed' ? '✓' : 
                                         status === 'in-progress' ? '🔄' : 
                                         status === 'error' ? '✗' : '○';
            }

            if (statusElement) {
                // Update status text
                statusElement.textContent = status === 'completed' ? 'Completed' : 
                                           status === 'in-progress' ? 'In Progress' : 
                                           status === 'error' ? 'Failed' : 'Pending';
            }
        } catch (error) {
            console.error('Error updating step:', error);
        }
    }

    /**
     * ✅ FIXED: Enhanced audit logging with safety checks
     */
    addToAuditLog(type, message) {
        if (!type || !message) return;

        try {
            const timestamp = new Date().toLocaleTimeString();
            this.auditLog.push({ timestamp, type, message });
            
            // Limit audit log size to prevent memory issues
            if (this.auditLog.length > 1000) {
                this.auditLog = this.auditLog.slice(-500);
            }
            
            // Update all expanded notifications
            this.notifications.forEach((notification, id) => {
                try {
                    if (notification.element && notification.element.classList.contains('expanded')) {
                        this.updateAuditLogDisplay(id);
                    }
                } catch (error) {
                    console.error('Error updating audit log display for notification:', id, error);
                }
            });
        } catch (error) {
            console.error('Error adding to audit log:', error);
        }
    }

    /**
     * ✅ FIXED: Enhanced audit log display with error handling
     */
    updateAuditLogDisplay(id) {
        if (!id) return;

        try {
            const logContainer = document.getElementById(`audit-log-${id}`);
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
     * ✅ FIXED: Enhanced notification removal with cleanup
     */
    removeNotification(id) {
        if (!id) return;

        try {
            const notification = this.notifications.get(id);
            if (!notification || !notification.element) return;

            notification.element.classList.remove('show');
            setTimeout(() => {
                try {
                    if (notification.element && notification.element.parentNode) {
                        notification.element.parentNode.removeChild(notification.element);
                    }
                    this.notifications.delete(id);
                } catch (error) {
                    console.error('Error removing notification element:', error);
                }
            }, 400);
        } catch (error) {
            console.error('Error removing notification:', error);
        }
    }

    /**
     * ✅ FIXED: Enhanced cleanup method
     */
    clearAllNotifications() {
        try {
            this.notifications.forEach((notification, id) => {
                this.removeNotification(id);
            });
            
            this.cleanup();
        } catch (error) {
            console.error('Error clearing notifications:', error);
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
