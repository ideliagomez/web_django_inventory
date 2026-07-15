from django.http import HttpResponse
from django.shortcuts import redirect
from django.contrib import messages

class DemoRestrictionsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check if it's a demo user
        if request.user.is_authenticated and request.user.username == 'demo':
            
            # ========== BLOCK ACTIONS ==========
        
            action = request.GET.get('action', '')
            if action in ['create', 'edit', 'delete']:
                messages.error(request, self.get_action_message(action))
                return redirect(self.get_redirect_url(request))
            
            if request.method == 'POST':
                
                if request.path not in ['/logout/', '/demo-login/']:
                    messages.error(request, self.get_post_message())
                    return redirect(self.get_redirect_url(request))
            
            
            blocked_paths = [
                '/purchases/new/',
                '/purchases/edit/',
                '/sales/new/',
                '/sales/edit/',
            ]
            
            for path in blocked_paths:
                if request.path.startswith(path):
                    messages.warning(request, "Demo mode - Restricted access")
                    return redirect('dashboard')
        
        response = self.get_response(request)
        return response
    
    def get_action_message(self, action):
        """Message based on the attempted action"""
        messages_dict = {
            'create': 'You cannot create new records in demo mode.',
            'edit': 'You cannot edit records in demo mode.',
            'delete': 'You cannot delete records in demo mode.',
        }
        return f" {messages_dict.get(action, 'Action not permitted')}"
    
    def get_post_message(self):
        """Message for POST forms"""
        return (
            "Form blocked - Demo mode\n"
            "To use all features, register your own account."
        )
    
    def get_redirect_url(self, request):
        """Determines where to redirect"""
        # Try to redirect to the previous page
        referer = request.META.get('HTTP_REFERER')
        if referer and referer.startswith(request.build_absolute_uri('/')[:-1]):
            return referer
        # If not, redirect to dashboard
        return 'dashboard'