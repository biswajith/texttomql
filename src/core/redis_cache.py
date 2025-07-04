"""Redis cache manager for schema caching."""

import json
import time
from typing import Dict, Any, Optional
import redis
from redis.exceptions import RedisError, ConnectionError as RedisConnectionError

from .config import config
from .logger import get_logger
from .exceptions import handle_exceptions

logger = get_logger(__name__)


class RedisCache:
    """Redis-based cache manager for schema data.

    This class provides a thin wrapper around the Redis client to manage caching
    of schema information. It handles connection, data serialization (JSON),
    setting/getting/deleting keys with TTL, and clearing cached data based on patterns.
    It also includes mechanisms to gracefully handle Redis connection errors and
    provides cache statistics.
    """
    
    def __init__(self):
        """
        Initializes the RedisCache manager.
        
        This constructor sets up the Redis client connection if caching is enabled
        in the application configuration (`config.REDIS_ENABLED`). It also defines
        the key prefix for all cache entries to avoid conflicts with other Redis data.
        If a connection cannot be established, caching will be gracefully disabled.
        """
        self.redis_client: Optional[redis.Redis] = None
        self.enabled = config.REDIS_ENABLED
        self.key_prefix = config.REDIS_KEY_PREFIX
        
        if self.enabled:
            self._connect()
        else:
            logger.info("Redis cache is disabled")
    
    def _connect(self) -> None:
        """Establish Redis connection."""
        try:
            # Create Redis connection
            connection_params = {
                'host': config.REDIS_HOST,
                'port': config.REDIS_PORT,
                'db': config.REDIS_DB,
                'decode_responses': True,
                'socket_timeout': 5,
                'socket_connect_timeout': 5,
                'retry_on_timeout': True,
                'health_check_interval': 30
            }
            
            # Add password if provided
            if config.REDIS_PASSWORD:
                connection_params['password'] = config.REDIS_PASSWORD
            
            self.redis_client = redis.Redis(**connection_params)
            
            # Test connection
            self.redis_client.ping()
            logger.info(f"Successfully connected to Redis at {config.REDIS_HOST}:{config.REDIS_PORT}")
            
        except RedisConnectionError as e:
            logger.warning(f"Failed to connect to Redis: {e}. Falling back to in-memory cache.")
            self.enabled = False
            self.redis_client = None
        except Exception as e:
            logger.warning(f"Unexpected Redis connection error: {e}. Falling back to in-memory cache.")
            self.enabled = False
            self.redis_client = None
    
    def _make_key(self, cache_key: str) -> str:
        """Create a Redis key with prefix."""
        return f"{self.key_prefix}{cache_key}"
    
    @handle_exceptions
    def get(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get cached data from Redis.
        
        Args:
            cache_key: Cache key to retrieve
            
        Returns:
            Cached data if found and not expired, None otherwise
        """
        if not self.enabled or not self.redis_client:
            return None
        
        try:
            redis_key = self._make_key(cache_key)
            cached_data_str = self.redis_client.get(redis_key)
            
            if cached_data_str is None:
                logger.debug(f"Cache miss for key: {cache_key}")
                return None
            
            # Parse cached data
            cached_data = json.loads(cached_data_str)
            
            # Check if expired
            if 'timestamp' in cached_data:
                age = time.time() - cached_data['timestamp']
                if age > config.SCHEMA_CACHE_TTL:
                    logger.debug(f"Cache expired for key: {cache_key} (age: {age:.1f}s)")
                    self.delete(cache_key)
                    return None
            
            logger.debug(f"Cache hit for key: {cache_key}")
            return cached_data
            
        except (RedisError, json.JSONDecodeError) as e:
            logger.warning(f"Redis cache get error for key {cache_key}: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error getting cache key {cache_key}: {e}")
            return None
    
    @handle_exceptions
    def set(self, cache_key: str, data: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set cached data in Redis.
        
        Args:
            cache_key: Cache key to set
            data: Data to cache
            ttl: Time to live in seconds (defaults to config.SCHEMA_CACHE_TTL)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            # Add timestamp to data
            cache_data = {
                **data,
                'timestamp': time.time()
            }
            
            redis_key = self._make_key(cache_key)
            cache_data_str = json.dumps(cache_data, default=self._json_serializer)
            
            # Set with TTL (add buffer to Redis TTL)
            redis_ttl = (ttl or config.SCHEMA_CACHE_TTL) + 300  # 5 min buffer
            
            result = self.redis_client.setex(redis_key, redis_ttl, cache_data_str)
            
            if result:
                logger.debug(f"Cached data for key: {cache_key} (TTL: {redis_ttl}s)")
                return True
            else:
                logger.warning(f"Failed to cache data for key: {cache_key}")
                return False
                
        except (RedisError, json.JSONEncodeError) as e:
            logger.warning(f"Redis cache set error for key {cache_key}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error setting cache key {cache_key}: {e}")
            return False
    
    @handle_exceptions
    def delete(self, cache_key: str) -> bool:
        """Delete cached data from Redis.
        
        Args:
            cache_key: Cache key to delete
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            redis_key = self._make_key(cache_key)
            result = self.redis_client.delete(redis_key)
            
            if result:
                logger.debug(f"Deleted cache key: {cache_key}")
                return True
            else:
                logger.debug(f"Cache key not found for deletion: {cache_key}")
                return False
                
        except RedisError as e:
            logger.warning(f"Redis cache delete error for key {cache_key}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error deleting cache key {cache_key}: {e}")
            return False
    
    @handle_exceptions
    def clear_all(self, pattern: Optional[str] = None) -> int:
        """Clear all cached data with optional pattern matching.
        
        Args:
            pattern: Pattern to match keys (e.g., "collection_*")
            
        Returns:
            Number of keys deleted
        """
        if not self.enabled or not self.redis_client:
            return 0
        
        try:
            if pattern:
                search_pattern = f"{self.key_prefix}{pattern}"
            else:
                search_pattern = f"{self.key_prefix}*"
            
            keys = self.redis_client.keys(search_pattern)
            
            if keys:
                deleted_count = self.redis_client.delete(*keys)
                logger.info(f"Cleared {deleted_count} cache entries matching pattern: {search_pattern}")
                return deleted_count
            else:
                logger.info(f"No cache entries found matching pattern: {search_pattern}")
                return 0
                
        except RedisError as e:
            logger.warning(f"Redis cache clear error: {e}")
            return 0
        except Exception as e:
            logger.error(f"Unexpected error clearing cache: {e}")
            return 0
    
    @handle_exceptions
    def get_cache_info(self) -> Dict[str, Any]:
        """Get cache statistics and information.
        
        Returns:
            Dictionary with cache statistics
        """
        info = {
            'enabled': self.enabled,
            'connected': self.redis_client is not None,
            'host': config.REDIS_HOST,
            'port': config.REDIS_PORT,
            'db': config.REDIS_DB,
            'key_prefix': self.key_prefix
        }
        
        if self.enabled and self.redis_client:
            try:
                # Get Redis info
                redis_info = self.redis_client.info()
                keys = self.redis_client.keys(f"{self.key_prefix}*")
                
                info.update({
                    'redis_version': redis_info.get('redis_version', 'unknown'),
                    'used_memory_human': redis_info.get('used_memory_human', 'unknown'),
                    'connected_clients': redis_info.get('connected_clients', 0),
                    'cached_keys_count': len(keys),
                    'cached_keys': [key.replace(self.key_prefix, '') for key in keys[:10]]  # First 10 keys
                })
                
            except RedisError as e:
                logger.warning(f"Error getting Redis info: {e}")
                info['error'] = str(e)
        
        return info
    
    def _json_serializer(self, obj):
        """JSON serializer for datetime and other objects."""
        if hasattr(obj, 'isoformat'):  # datetime objects
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):  # Custom objects
            return obj.__dict__
        else:
            return str(obj)
    
    def close(self) -> None:
        """Close Redis connection."""
        if self.redis_client:
            try:
                self.redis_client.close()
                logger.info("Redis connection closed")
            except Exception as e:
                logger.warning(f"Error closing Redis connection: {e}")
            finally:
                self.redis_client = None


# Global cache instance
redis_cache = RedisCache() 