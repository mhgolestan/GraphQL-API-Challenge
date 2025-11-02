import graphene
from graphene import relay, ObjectType, String, Boolean, Field, Mutation, Union, List
from graphene_django import DjangoObjectType
import asyncio
from concurrent.futures import ThreadPoolExecutor
from core.models import User, DeployedApp, Plan
from core.dataloaders import UserLoader, AppLoader


# Thread pool for running async code from sync context
_executor = ThreadPoolExecutor(max_workers=10)


def run_async(coro):
    """Run async coroutine from sync context"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    if loop.is_running():
        future = _executor.submit(asyncio.run, coro)
        return future.result()
    else:
        return loop.run_until_complete(coro)


def get_dataloaders(info):
    """Get or create dataloaders from context"""
    if not hasattr(info.context, 'dataloaders'):
        info.context.dataloaders = {
            'user_loader': UserLoader(),
            'app_loader': AppLoader(),
        }
    return info.context.dataloaders


class UserNode(DjangoObjectType):
    """User type implementing relay.Node interface"""
    class Meta:
        model = User
        fields = ('username', 'plan')
        interfaces = (relay.Node,)
    
    id = graphene.ID(required=True)
    username = String(required=True)
    plan = String(required=True)
    
    @classmethod
    def get_node(cls, info, id):
        """Resolve a user node by its global ID"""
        try:
            if not id.startswith('u_'):
                return None
            
            dataloaders = get_dataloaders(info)
            user_loader = dataloaders['user_loader']
            
            user = run_async(user_loader.load(id))
            return user
        except Exception:
            return None
    
    def resolve_id(self, info):
        """Get the global ID for a User instance"""
        return self.user_id
    
    def resolve_username(self, info):
        """Get username from User"""
        return self.username
    
    def resolve_plan(self, info):
        """Get plan from User"""
        return self.plan


class AppNode(DjangoObjectType):
    """App type implementing relay.Node interface"""
    class Meta:
        model = DeployedApp
        fields = ('active',)
        interfaces = (relay.Node,)
    
    id = graphene.ID(required=True)
    active = Boolean(required=True)
    
    @classmethod
    def get_node(cls, info, id):
        """Resolve an app node by its global ID"""
        try:
            if not id.startswith('app_'):
                return None
            
            dataloaders = get_dataloaders(info)
            app_loader = dataloaders['app_loader']
            
            app = run_async(app_loader.load(id))
            return app
        except Exception:
            return None
    
    def resolve_id(self, info):
        """Get the global ID for a DeployedApp instance"""
        return self.app_id
    
    def resolve_active(self, info):
        """Get active status from DeployedApp"""
        return self.active


class NodeUnion(Union):
    """Union type for node types"""
    class Meta:
        types = (UserNode, AppNode)


class UpgradeAccountResult(ObjectType):
    success = Boolean(required=True)
    user = Field(UserNode)
    error = String()


class DowngradeAccountResult(ObjectType):
    success = Boolean(required=True)
    user = Field(UserNode)
    error = String()


class UpgradeAccount(Mutation):
    """Upgrade user account to Pro plan"""
    class Arguments:
        user_id = String(required=True)
    
    Output = UpgradeAccountResult
    
    @staticmethod
    async def mutate_async(root, info, user_id):
        """Async mutation handler"""
        try:
            user = await User.objects.filter(user_id=user_id).afirst()
            if not user:
                return UpgradeAccountResult(
                    success=False,
                    error=f"User with ID {user_id} not found"
                )
            
            user.plan = Plan.PRO
            await user.asave()
            
            return UpgradeAccountResult(
                success=True,
                user=user,
                error=None
            )
        except Exception as e:
            return UpgradeAccountResult(
                success=False,
                error=str(e)
            )
    
    def mutate(self, info, user_id):
        """Sync wrapper for async mutation"""
        return run_async(UpgradeAccount.mutate_async(None, info, user_id))


class DowngradeAccount(Mutation):
    """Downgrade user account to Hobby plan"""
    class Arguments:
        user_id = String(required=True)
    
    Output = DowngradeAccountResult
    
    @staticmethod
    async def mutate_async(root, info, user_id):
        """Async mutation handler"""
        try:
            user = await User.objects.filter(user_id=user_id).afirst()
            if not user:
                return DowngradeAccountResult(
                    success=False,
                    error=f"User with ID {user_id} not found"
                )
            
            user.plan = Plan.HOBBY
            await user.asave()
            
            return DowngradeAccountResult(
                success=True,
                user=user,
                error=None
            )
        except Exception as e:
            return DowngradeAccountResult(
                success=False,
                error=str(e)
            )
    
    def mutate(self, info, user_id):
        """Sync wrapper for async mutation"""
        return run_async(DowngradeAccount.mutate_async(None, info, user_id))


class Query(ObjectType):
    """Root query"""
    node = Field(
        NodeUnion,
        id=graphene.ID(required=True, description="The ID of the node")
    )
    users = List(UserNode, description="Get all users")
    apps = List(AppNode, description="Get all apps")
    
    def resolve_node(self, info, id):
        """Global relay node query"""
        if id.startswith('u_'):
            return UserNode.get_node(info, id)
        
        if id.startswith('app_'):
            return AppNode.get_node(info, id)
        
        return None
    
    def resolve_users(self, info):
        """Resolve all users"""
        async def fetch_users():
            users = []
            async for user in User.objects.all():
                users.append(user)
            return users
        return run_async(fetch_users())
    
    def resolve_apps(self, info):
        """Resolve all apps"""
        async def fetch_apps():
            apps = []
            async for app in DeployedApp.objects.all():
                apps.append(app)
            return apps
        return run_async(fetch_apps())


class Mutation(ObjectType):
    """Root mutation"""
    upgrade_account = UpgradeAccount.Field()
    downgrade_account = DowngradeAccount.Field()


schema = graphene.Schema(query=Query, mutation=Mutation)

