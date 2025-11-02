import asyncio
from typing import List, Dict, Optional
from .models import User, DeployedApp


class UserLoader:
    """DataLoader for batching User queries"""
    def __init__(self):
        self.cache: Dict[str, Optional[User]] = {}
        self.batch: List[str] = []
        self._loading: Optional[asyncio.Task] = None
        self._lock: Optional[asyncio.Lock] = None
    
    def _get_lock(self):
        """Get or create the lock lazily"""
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock
    
    async def load(self, user_id: str) -> Optional[User]:
        if user_id in self.cache:
            return self.cache[user_id]
        
        async with self._get_lock():
            if user_id in self.cache:
                return self.cache[user_id]
            
            if user_id not in self.batch:
                self.batch.append(user_id)
            
            if self._loading is None or self._loading.done():
                self._loading = asyncio.create_task(self._load_batch())
        
        if self._loading:
            await self._loading
        
        return self.cache.get(user_id)
    
    async def _load_batch(self):
        unique_ids = list(set(self.batch))
        self.batch = []
        
        if not unique_ids:
            return
        
        users = [user async for user in User.objects.filter(user_id__in=unique_ids)]
        user_dict = {u.user_id: u for u in users}
        
        for uid in unique_ids:
            self.cache[uid] = user_dict.get(uid)


class AppLoader:
    """DataLoader for batching DeployedApp queries"""
    def __init__(self):
        self.cache: Dict[str, Optional[DeployedApp]] = {}
        self.batch: List[str] = []
        self._loading: Optional[asyncio.Task] = None
        self._lock: Optional[asyncio.Lock] = None
    
    def _get_lock(self):
        """Get or create the lock lazily"""
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock
    
    async def load(self, app_id: str) -> Optional[DeployedApp]:
        if app_id in self.cache:
            return self.cache[app_id]
        
        async with self._get_lock():
            if app_id in self.cache:
                return self.cache[app_id]
            
            if app_id not in self.batch:
                self.batch.append(app_id)
            
            if self._loading is None or self._loading.done():
                self._loading = asyncio.create_task(self._load_batch())
        
        if self._loading:
            await self._loading
        
        return self.cache.get(app_id)
    
    async def _load_batch(self):
        unique_ids = list(set(self.batch))
        self.batch = []
        
        if not unique_ids:
            return
        
        apps = [app async for app in DeployedApp.objects.filter(app_id__in=unique_ids)]
        app_dict = {a.app_id: a for a in apps}
        
        for aid in unique_ids:
            self.cache[aid] = app_dict.get(aid)

