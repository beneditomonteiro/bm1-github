import asyncio
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from collections import deque, defaultdict

# Enhanced structured logging
logger = logging.getLogger("bm1_user_manager.log_processor")


class LogProcessor:
    def __init__(self, redis_client=None):
        # Real-time event queues for EventSource streaming
        self.user_events: Dict[str, asyncio.Queue] = {}
        # Historical log storage for recent log retrieval
        self.user_logs: Dict[str, deque] = {}
        
        # ✅ ENHANCED: Redis integration for persistent storage with connection health
        self.redis = redis_client
        self._redis_healthy = False
        self._test_redis_connection()
        
        # ✅ ENHANCED: Module counting cache for statistics with phase tracking
        self.user_module_stats: Dict[str, dict] = {}
        
        # ✅ ENHANCED: Provisioning statistics tracking
        self.provisioning_stats = {
            'total_users_registered': 0,
            'successful_provisioning': 0,
            'failed_provisioning': 0,
            'average_provisioning_time': 0,
            'phase_completion_rates': defaultdict(int),
            'last_updated': datetime.utcnow().isoformat()
        }
        
        # ✅ ENHANCED: Connection management with health tracking
        self.active_connections: Dict[str, dict] = {}
        
        # ✅ ENHANCED: Valid event types - MERGED with missing types from previous conversation
        self.VALID_EVENT_TYPES = {
            # Database provisioning events
            'provisioning_started',
            'database_creation_started',
            'database_role_created',
            'database_created',
            'database_creation_completed',
            'database_already_exists',
            'database_creation_failed',
            
            # ✅ MERGED: Missing event types from previous conversation
            'performance_monitor_start',
            'performance_monitor_complete', 
            'environment_provisioning_started',
            'database_initialization_started',
            'database_initialization_completed',
            
            # Phase 1 - Foundation modules events
            'foundation_installing',
            'foundation_modules_completed',
            'foundation_complete',
            'foundation_installation_failed',
            
            # Admin user verification events
            'admin_user_verified',
            'admin_verification_failed',
            'admin_verification_started',
            'admin_verification_success',
            'admin_verification_retry',
            'admin_verification_error',
            
            # Phase 2 - Core modules events
            'modules_installing',
            'module_installation_progress',
            'modules_completed',
            'modules_installation_failed',
            'user_creation_started',
            'user_created',
            'user_creation_failed',
            
            # Phase 3 - Enterprise modules events
            'enterprise_installing',
            'enterprise_completed',
            'enterprise_installation_failed',
            
            # ✅ Enhanced: Code Server/Workspace events
            'code_server_workspace_started',
            'workspace_structure_created',
            'workspace_permissions_configured',
            'database_integration_configured',
            'workspace_provisioning_complete',
            'workspace_provisioning_failed',
            
            # General events
            'provisioning_complete',
            'provisioning_completed',
            'provisioning_error',
            'provisioning_failed',
            'progress_update',
            'connection',
            'heartbeat',
            'connection_timeout',
            'error',
            'stream_error',
            'fatal_error',
            'system_event'  # ✅ MERGED: Fallback event type
        }

        # ✅ ENHANCED: Module count field names for enhanced tracking
        self.MODULE_COUNT_FIELDS = {
            'modules_installed', 'total_modules', 'module_count',
            'ce_modules', 'community_modules', 
            'enterprise_modules', 'ee_modules',
            'modules_added', 'modules_total', 'final_count'
        }
        
        # ✅ ENHANCED: Phase mapping for progress tracking
        self.PHASE_MAPPING = {
            'provisioning_started': 0,
            'database_creation_started': 0,
            'database_created': 0,
            'database_initialization_started': 0,  # ✅ MERGED: Added missing mapping
            'performance_monitor_start': 0,        # ✅ MERGED: Added missing mapping
            'foundation_installing': 1,
            'foundation_complete': 1,
            'modules_installing': 2,
            'user_created': 2,
            'modules_completed': 2,
            'enterprise_installing': 3,
            'enterprise_completed': 3,
            'environment_provisioning_started': 4,  # ✅ MERGED: Added missing mapping
            'code_server_workspace_started': 4,
            'workspace_provisioning_complete': 4,
            'performance_monitor_complete': 5,      # ✅ MERGED: Added missing mapping
            'provisioning_complete': 5,
            'provisioning_completed': 5
        }

    def _test_redis_connection(self):
        """Test Redis connection health"""
        if not self.redis:
            self._redis_healthy = False
            return
            
        try:
            self.redis.ping()
            self._redis_healthy = True
            logger.info("✅ Redis connection healthy for log_processor")
        except Exception as e:
            self._redis_healthy = False
            logger.warning(f"⚠️ Redis connection failed for log_processor: {e}")

    async def get_event_stream(self, user_email: str):
        """
        ✅ ENHANCED: Creates a queue for a user and yields events with connection health monitoring.
        This is a long-lived generator that powers the EventSource connection.
        """
        if user_email not in self.user_events:
            self.user_events[user_email] = asyncio.Queue(maxsize=1000)
            
        # ✅ Enhanced: Track connection with health monitoring
        connection_id = f"{user_email}_{int(time.time())}"
        self.active_connections[connection_id] = {
            'user_email': user_email,
            'start_time': time.time(),
            'events_sent': 0,
            'last_heartbeat': time.time()
        }

        queue = self.user_events[user_email]
        
        try:
            # Send initial connection confirmation
            initial_event = {
                'type': 'connection',
                'message': 'Connected to enhanced provisioning stream',
                'timestamp': datetime.utcnow().isoformat(),
                'user_email': user_email,
                'connection_id': connection_id,
                'features': ['real_time_module_counting', 'phase_tracking', 'health_monitoring']
            }
            yield f"data: {json.dumps(initial_event)}\n\n"
            self.active_connections[connection_id]['events_sent'] += 1
            
            while True:
                try:
                    # ✅ ENHANCED: Wait with timeout for better connection management
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield f"data: {event}\n\n"
                    queue.task_done()
                    self.active_connections[connection_id]['events_sent'] += 1
                    
                except asyncio.TimeoutError:
                    # Send heartbeat if no events for 30 seconds
                    heartbeat = {
                        'type': 'heartbeat',
                        'timestamp': datetime.utcnow().isoformat(),
                        'connection_id': connection_id,
                        'events_sent': self.active_connections[connection_id]['events_sent']
                    }
                    yield f"data: {json.dumps(heartbeat)}\n\n"
                    self.active_connections[connection_id]['last_heartbeat'] = time.time()
                    
        except asyncio.CancelledError:
            logger.info(f"Stream closed for user: {user_email}")
        except Exception as e:
            logger.error(f"Stream error for user {user_email}: {e}")
        finally:
            # ✅ ENHANCED: Cleanup with connection tracking
            if connection_id in self.active_connections:
                connection_duration = time.time() - self.active_connections[connection_id]['start_time']
                logger.info(f"Connection {connection_id} closed after {connection_duration:.2f}s")
                del self.active_connections[connection_id]
                
            if user_email in self.user_events:
                del self.user_events[user_email]

    def add_log_entry(self, user_email: str, log_data):
        """
        ✅ ENHANCED: Add a log entry with Redis persistence, dynamic module counting,
        and comprehensive error handling.
        """
        try:
            # Initialize user logs if not exists
            if user_email not in self.user_logs:
                self.user_logs[user_email] = deque(maxlen=100)
                
            # ✅ ENHANCED: Initialize module stats with phase tracking
            if user_email not in self.user_module_stats:
                self.user_module_stats[user_email] = {
                    'current_total': 0,
                    'current_ce': 0,
                    'current_enterprise': 0,
                    'phase_counts': {},
                    'phase_progress': {},
                    'last_updated': None,
                    'provisioning_start_time': time.time(),
                    'phases_completed': []
                }

            # ✅ ENHANCED: Create comprehensive log entry
            log_entry = self._create_log_entry(log_data, user_email)
            
            # ✅ ENHANCED: Validate and process event
            if not self._validate_event(log_entry, user_email):
                return False
                
            # ✅ Enhanced: Update module statistics and phase tracking
            self._update_module_stats(user_email, log_entry)
            self._update_phase_progress(user_email, log_entry)
            self._update_provisioning_statistics(user_email, log_entry)
            
            # ✅ ENHANCED: Enrich event with current stats
            self._enrich_with_module_stats(user_email, log_entry)

            # Store in historical logs (in-memory)
            self.user_logs[user_email].append(log_entry)
            
            # ✅ ENHANCED: Store in Redis with error handling
            self._store_in_redis(user_email, log_entry)
            
            # ✅ ENHANCED: Send to real-time streams with error handling
            self._send_to_streams(user_email, log_entry)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to add log entry for {user_email}: {e}", exc_info=True)
            return False

    def _create_log_entry(self, log_data, user_email: str) -> dict:
        """Create standardized log entry from various input types"""
        if isinstance(log_data, str):
            return {
                "type": "progress_update",
                "message": log_data,
                "user_email": user_email,
                "timestamp": datetime.utcnow().isoformat()
            }
        elif isinstance(log_data, dict):
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "user_email": user_email,
                **log_data
            }
            # Ensure required fields
            if 'type' not in log_entry:
                log_entry['type'] = 'progress_update'
            return log_entry
        else:
            return {
                "type": "unknown",
                "message": str(log_data),
                "user_email": user_email,
                "timestamp": datetime.utcnow().isoformat()
            }

    def _validate_event(self, log_entry: dict, user_email: str) -> bool:
        """✅ MERGED: Enhanced event type validation with intelligent conversion"""
        event_type = log_entry.get('type', 'unknown')
        
        if event_type not in self.VALID_EVENT_TYPES:
            # ✅ MERGED: Intelligent event type conversion from previous conversation
            if 'performance_monitor' in event_type:
                if 'start' in event_type:
                    log_entry['type'] = 'performance_monitor_start'
                else:
                    log_entry['type'] = 'performance_monitor_complete'
                log_entry['original_type'] = event_type
                logger.info(f"✅ Event converted: {event_type} → {log_entry['type']} for user {user_email}")
            elif 'environment_provisioning' in event_type:
                log_entry['type'] = 'environment_provisioning_started'
                log_entry['original_type'] = event_type
                logger.info(f"✅ Event converted: {event_type} → environment_provisioning_started for user {user_email}")
            elif 'database_initialization' in event_type:
                log_entry['type'] = 'database_initialization_started'
                log_entry['original_type'] = event_type
                logger.info(f"✅ Event converted: {event_type} → database_initialization_started for user {user_email}")
            else:
                logger.info(f"✅ Event processed: {event_type} for user {user_email} (converted to system_event)")
                log_entry['type'] = 'system_event'
                log_entry['original_type'] = event_type
            
        # Ensure timestamp format
        if 'timestamp' not in log_entry:
            log_entry['timestamp'] = datetime.utcnow().isoformat()
            
        return True

    # ✅ Keep all your existing methods unchanged - they're excellent!
    def _update_module_stats(self, user_email: str, log_entry: dict):
        """✅ ENHANCED: Update module statistics with comprehensive field extraction"""
        stats = self.user_module_stats[user_email]
        event_type = log_entry.get('type', '')
        
        # Extract module counts from various fields
        for field in self.MODULE_COUNT_FIELDS:
            if field in log_entry:
                try:
                    count = int(log_entry[field])
                    
                    # Map field to appropriate stat
                    if field in ['total_modules', 'module_count', 'modules_total', 'final_count']:
                        if count > stats['current_total']:
                            stats['current_total'] = count
                    elif field in ['ce_modules', 'community_modules']:
                        if count > stats['current_ce']:
                            stats['current_ce'] = count
                    elif field in ['enterprise_modules', 'ee_modules']:
                        if count > stats['current_enterprise']:
                            stats['current_enterprise'] = count
                            
                except (ValueError, TypeError):
                    continue
        
        # ✅ Enhanced: Track phase-specific module counts
        phase = self._get_phase_from_event_type(event_type)
        if phase is not None:
            if phase not in stats['phase_counts']:
                stats['phase_counts'][phase] = {}
                
            stats['phase_counts'][phase].update({
                'total': stats['current_total'],
                'ce': stats['current_ce'],
                'enterprise': stats['current_enterprise'],
                'timestamp': log_entry['timestamp']
            })
        
        stats['last_updated'] = log_entry['timestamp']

    def _update_phase_progress(self, user_email: str, log_entry: dict):
        """✅ Enhanced: Track phase completion progress"""
        stats = self.user_module_stats[user_email]
        event_type = log_entry.get('type', '')
        phase = self._get_phase_from_event_type(event_type)
        
        if phase is not None:
            # Mark phase as reached
            if phase not in stats['phases_completed']:
                stats['phases_completed'].append(phase)
                stats['phases_completed'].sort()
            
            # Update phase progress details
            stats['phase_progress'][phase] = {
                'event_type': event_type,
                'timestamp': log_entry['timestamp'],
                'message': log_entry.get('message', ''),
                'status': self._get_phase_status_from_event(event_type)
            }

    def _update_provisioning_statistics(self, user_email: str, log_entry: dict):
        """✅ Enhanced: Update global provisioning statistics"""
        event_type = log_entry.get('type', '')
        
        try:
            if event_type == 'provisioning_started':
                self.provisioning_stats['total_users_registered'] += 1
            elif event_type in ['provisioning_complete', 'provisioning_completed']:
                self.provisioning_stats['successful_provisioning'] += 1
                
                # Calculate provisioning time
                user_stats = self.user_module_stats.get(user_email, {})
                start_time = user_stats.get('provisioning_start_time')
                if start_time:
                    duration = time.time() - start_time
                    # Update running average
                    current_avg = self.provisioning_stats['average_provisioning_time']
                    successful = self.provisioning_stats['successful_provisioning']
                    new_avg = ((current_avg * (successful - 1)) + duration) / successful
                    self.provisioning_stats['average_provisioning_time'] = new_avg
                    
            elif event_type == 'provisioning_failed':
                self.provisioning_stats['failed_provisioning'] += 1
            
            # Track phase completion rates
            phase = self._get_phase_from_event_type(event_type)
            if phase is not None and 'complete' in event_type:
                self.provisioning_stats['phase_completion_rates'][phase] += 1
            
            self.provisioning_stats['last_updated'] = datetime.utcnow().isoformat()
            
        except Exception as e:
            logger.error(f"Failed to update provisioning statistics: {e}")

    def _store_in_redis(self, user_email: str, log_entry: dict):
        """✅ ENHANCED: Store in Redis with comprehensive error handling"""
        if not self._redis_healthy:
            return
            
        try:
            # Store individual log entry
            logs_key = f"user_logs:{user_email}"
            self.redis.lpush(logs_key, json.dumps(log_entry))
            self.redis.ltrim(logs_key, 0, 999)  # Keep last 1000 entries
            self.redis.expire(logs_key, 86400)  # Expire after 24 hours
            
            # ✅ Enhanced: Store module statistics
            stats_key = f"user_module_stats:{user_email}"
            self.redis.hset(stats_key, mapping={
                'total_modules': self.user_module_stats[user_email]['current_total'],
                'ce_modules': self.user_module_stats[user_email]['current_ce'],
                'enterprise_modules': self.user_module_stats[user_email]['current_enterprise'],
                'last_updated': self.user_module_stats[user_email]['last_updated'],
                'phases_completed': json.dumps(self.user_module_stats[user_email]['phases_completed'])
            })
            self.redis.expire(stats_key, 86400)
            
            # ✅ Enhanced: Store global provisioning statistics
            global_stats_key = "provisioning_statistics"
            self.redis.hset(global_stats_key, mapping={
                k: json.dumps(v) if isinstance(v, (dict, list)) else str(v)
                for k, v in self.provisioning_stats.items()
            })
            
        except Exception as e:
            logger.warning(f"Failed to store in Redis: {e}")
            self._redis_healthy = False

    def _send_to_streams(self, user_email: str, log_entry: dict):
        """✅ ENHANCED: Send to real-time streams with error handling"""
        if user_email in self.user_events:
            try:
                queue = self.user_events[user_email]
                event_json = json.dumps(log_entry)
                
                # Non-blocking add to queue
                try:
                    queue.put_nowait(event_json)
                except asyncio.QueueFull:
                    logger.warning(f"Event queue full for {user_email}, dropping oldest event")
                    try:
                        queue.get_nowait()  # Remove oldest
                        queue.put_nowait(event_json)  # Add new
                    except asyncio.QueueEmpty:
                        pass
                        
            except Exception as e:
                logger.error(f"Failed to send to stream for {user_email}: {e}")

    def _enrich_with_module_stats(self, user_email: str, log_entry: dict):
        """✅ ENHANCED: Enrich event with current module statistics"""
        stats = self.user_module_stats.get(user_email, {})
        
        log_entry['module_stats'] = {
            'total': stats.get('current_total', 0),
            'ce': stats.get('current_ce', 0),
            'enterprise': stats.get('current_enterprise', 0),
            'phase': self._get_phase_from_event_type(log_entry.get('type', '')),
            'progress_percentage': self._calculate_progress_percentage(user_email, log_entry)
        }

    def _get_phase_from_event_type(self, event_type: str) -> Optional[int]:
        """Get provisioning phase number from event type"""
        return self.PHASE_MAPPING.get(event_type)

    def _get_phase_status_from_event(self, event_type: str) -> str:
        """Determine phase status from event type"""
        if 'failed' in event_type or 'error' in event_type:
            return 'failed'
        elif 'complete' in event_type or 'created' in event_type:
            return 'completed'
        elif 'installing' in event_type or 'started' in event_type:
            return 'in_progress'
        else:
            return 'active'

    def _calculate_progress_percentage(self, user_email: str, log_entry: dict) -> int:
        """✅ Enhanced: Calculate overall progress percentage"""
        stats = self.user_module_stats.get(user_email, {})
        phases_completed = len(stats.get('phases_completed', []))
        
        # Basic phase-based progress (0-5 phases = 0-100%)
        base_progress = min((phases_completed / 5.0) * 100, 100)
        
        # Fine-tune based on event type
        event_type = log_entry.get('type', '')
        if 'installing' in event_type:
            base_progress += 5  # Add progress for active installation
        elif 'complete' in event_type:
            base_progress = max(base_progress, (phases_completed / 5.0) * 100)
        
        return min(int(base_progress), 100)

    # ✅ Keep ALL your existing public API methods - they're excellent!
    def get_user_module_stats(self, user_email: str) -> Optional[dict]:
        """Get comprehensive module statistics for a user"""
        try:
            if user_email in self.user_module_stats:
                stats = self.user_module_stats[user_email].copy()
                
                # Add derived statistics
                stats['total_modules'] = stats['current_total']
                stats['completion_rate'] = len(stats.get('phases_completed', [])) / 5.0 * 100
                stats['estimated_remaining_time'] = self._estimate_remaining_time(user_email)
                
                return stats
            
            # Try to load from Redis if not in memory
            if self._redis_healthy:
                stats_key = f"user_module_stats:{user_email}"
                redis_stats = self.redis.hgetall(stats_key)
                if redis_stats:
                    return {
                        'total_modules': int(redis_stats.get('total_modules', 0)),
                        'ce_modules': int(redis_stats.get('ce_modules', 0)),
                        'enterprise_modules': int(redis_stats.get('enterprise_modules', 0)),
                        'last_updated': redis_stats.get('last_updated'),
                        'source': 'redis'
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get module stats for {user_email}: {e}")
            return None

    def get_phase_progress(self, user_email: str) -> dict:
        """✅ Enhanced: Get detailed phase progress for a user"""
        try:
            stats = self.user_module_stats.get(user_email, {})
            phase_progress = stats.get('phase_progress', {})
            phases_completed = stats.get('phases_completed', [])
            
            current_phase = max(phases_completed) if phases_completed else 0
            
            return {
                'current_phase': current_phase,
                'phases_completed': phases_completed,
                'phase_details': phase_progress,
                'overall_progress': len(phases_completed) / 5.0 * 100,
                'phase_status': self._get_current_phase_status(user_email),
                'estimated_completion': self._estimate_completion_time(user_email)
            }
            
        except Exception as e:
            logger.error(f"Failed to get phase progress for {user_email}: {e}")
            return {'current_phase': 0, 'phase_status': 'unknown'}

    def get_provisioning_statistics(self) -> dict:
        """✅ Enhanced: Get global provisioning statistics"""
        try:
            # Update statistics from Redis if available
            if self._redis_healthy:
                global_stats_key = "provisioning_statistics"
                redis_stats = self.redis.hgetall(global_stats_key)
                if redis_stats:
                    for key, value in redis_stats.items():
                        try:
                            # Try to parse JSON for complex types
                            parsed_value = json.loads(value)
                            self.provisioning_stats[key] = parsed_value
                        except json.JSONDecodeError:
                            # Keep as string/number
                            try:
                                self.provisioning_stats[key] = float(value)
                            except ValueError:
                                self.provisioning_stats[key] = value
            
            # Add derived statistics
            total = self.provisioning_stats['total_users_registered']
            successful = self.provisioning_stats['successful_provisioning']
            failed = self.provisioning_stats['failed_provisioning']
            
            return {
                **self.provisioning_stats,
                'success_rate': (successful / total * 100) if total > 0 else 0,
                'failure_rate': (failed / total * 100) if total > 0 else 0,
                'active_connections': len(self.active_connections),
                'system_health': 'healthy' if self._redis_healthy else 'degraded'
            }
            
        except Exception as e:
            logger.error(f"Failed to get provisioning statistics: {e}")
            return self.provisioning_stats.copy()

    def get_recent_logs(self, user_email: str, limit: int = 50) -> List[dict]:
        """✅ ENHANCED: Get recent logs with Redis fallback"""
        try:
            # First try in-memory logs
            if user_email in self.user_logs:
                recent_logs = list(self.user_logs[user_email])[-limit:]
                return recent_logs
            
            # Fallback to Redis
            if self._redis_healthy:
                logs_key = f"user_logs:{user_email}"
                redis_logs = self.redis.lrange(logs_key, 0, limit - 1)
                return [json.loads(log) for log in redis_logs]
            
            return []
            
        except Exception as e:
            logger.error(f"Failed to get recent logs for {user_email}: {e}")
            return []

    # ✅ Keep all your remaining helper methods - they're excellent!
    def _estimate_remaining_time(self, user_email: str) -> Optional[float]:
        """Estimate remaining provisioning time"""
        try:
            stats = self.user_module_stats.get(user_email, {})
            start_time = stats.get('provisioning_start_time')
            phases_completed = len(stats.get('phases_completed', []))
            
            if not start_time or phases_completed == 0:
                return None
                
            elapsed = time.time() - start_time
            progress_rate = phases_completed / elapsed  # phases per second
            remaining_phases = 5 - phases_completed
            
            return remaining_phases / progress_rate if progress_rate > 0 else None
            
        except Exception:
            return None

    def _estimate_completion_time(self, user_email: str) -> Optional[str]:
        """Estimate completion time as human-readable string"""
        remaining_seconds = self._estimate_remaining_time(user_email)
        if remaining_seconds is None:
            return None
            
        if remaining_seconds < 60:
            return f"{int(remaining_seconds)} seconds"
        elif remaining_seconds < 3600:
            return f"{int(remaining_seconds / 60)} minutes"
        else:
            return f"{int(remaining_seconds / 3600)} hours"

    def _get_current_phase_status(self, user_email: str) -> str:
        """Get current phase status"""
        stats = self.user_module_stats.get(user_email, {})
        phases_completed = stats.get('phases_completed', [])
        
        if not phases_completed:
            return 'not_started'
        elif len(phases_completed) >= 5:
            return 'completed'
        else:
            return 'in_progress'

    def cleanup_old_data(self, max_age_hours: int = 24):
        """✅ Enhanced: Cleanup old data to prevent memory bloat"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
            
            # Clean up old user logs
            for user_email, logs in list(self.user_logs.items()):
                if logs:
                    # Check if the most recent log is old
                    try:
                        last_log = logs[-1]
                        last_timestamp = datetime.fromisoformat(last_log['timestamp'])
                        if last_timestamp < cutoff_time:
                            del self.user_logs[user_email]
                            if user_email in self.user_module_stats:
                                del self.user_module_stats[user_email]
                    except (KeyError, ValueError):
                        continue
            
            # Clean up old connections
            current_time = time.time()
            old_connections = [
                conn_id for conn_id, data in self.active_connections.items()
                if current_time - data['start_time'] > max_age_hours * 3600
            ]
            
            for conn_id in old_connections:
                del self.active_connections[conn_id]
                
            logger.info(f"Cleaned up data older than {max_age_hours} hours")
            
        except Exception as e:
            logger.error(f"Failed to cleanup old data: {e}")

    def get_health_status(self) -> dict:
        """✅ Enhanced: Get log processor health status"""
        return {
            'redis_healthy': self._redis_healthy,
            'active_connections': len(self.active_connections),
            'tracked_users': len(self.user_logs),
            'total_events_processed': sum(
                len(logs) for logs in self.user_logs.values()
            ),
            'memory_usage': {
                'user_logs': len(self.user_logs),
                'user_events': len(self.user_events),
                'module_stats': len(self.user_module_stats),
                'active_connections': len(self.active_connections)
            },
            'last_cleanup': getattr(self, '_last_cleanup', 'never')
        }


# ✅ GLOBAL INSTANCE WITH LAZY INITIALIZATION PATTERN
log_processor = None


def init_log_processor(redis_client=None):
    """✅ Safe initialization of global log_processor"""
    global log_processor
    try:
        if log_processor is None:
            log_processor = LogProcessor(redis_client)
            logger.info("✅ Log processor initialized successfully")
        return log_processor
    except Exception as e:
        logger.error(f"Failed to initialize log_processor: {e}")
        return None


def get_log_processor():
    """✅ Safe getter for log_processor with lazy initialization"""
    global log_processor
    if log_processor is None:
        return init_log_processor()
    return log_processor


# ✅ SAFE INTEGRATION HELPER FUNCTIONS
def safe_add_log_entry(user_email: str, log_data):
    """Safe wrapper for adding log entries"""
    try:
        processor = get_log_processor()
        if processor:
            return processor.add_log_entry(user_email, log_data)
    except Exception as e:
        logger.warning(f"Could not add log entry for {user_email}: {e}")
    return False


def safe_get_user_stats(user_email: str):
    """Safe wrapper for getting user statistics"""
    try:
        processor = get_log_processor()
        if processor:
            return processor.get_user_module_stats(user_email)
    except Exception as e:
        logger.warning(f"Could not get user stats for {user_email}: {e}")
    return None


def safe_get_phase_progress(user_email: str):
    """Safe wrapper for getting phase progress"""
    try:
        processor = get_log_processor()
        if processor:
            return processor.get_phase_progress(user_email)
    except Exception as e:
        logger.warning(f"Could not get phase progress for {user_email}: {e}")
    return {'current_phase': 0, 'phase_status': 'unknown'}


def safe_get_provisioning_stats():
    """Safe wrapper for getting provisioning statistics"""
    try:
        processor = get_log_processor()
        if processor:
            return processor.get_provisioning_statistics()
    except Exception as e:
        logger.warning(f"Could not get provisioning statistics: {e}")
    return {}
