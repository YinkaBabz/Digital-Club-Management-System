from django.shortcuts import render
from django.views import generic
from django.contrib.auth.mixins import LoginRequiredMixin
from .mixin import OrganizorAndLoginRequiredMixin
from leads.models import Agent,UserProfile
from django.shortcuts import reverse
from .forms import AgentCreateForm
from django.core.mail import send_mail
import random
# Create your views here.

class AgentListView  (OrganizorAndLoginRequiredMixin,generic.ListView):
    template_name="agents/agents_list.html"
    
    def get_queryset(self):
        organization=self.request.user.userprofile #requests user logged in user profile which is the organisation
        return Agent.objects.filter(organization=organization)#makes sure only to display userprofile coinciding with user logged in
        
    # queryset=Agent.objects.all()
    # def get_queryset(self):
    #     return Agent.objects.all()
    # context_object_name="agents"
    
class AgentCreateView(OrganizorAndLoginRequiredMixin,generic.CreateView):
    template_name="agents/agent_create.html"
    form_class=AgentCreateForm
    
    def get_success_url(self):
        return reverse("agents:agent_list")
    
    def form_valid(self,form):
         user=form.save(commit=False)
         user.is_agent=True
         user.is_activity_center_staff=False
         user.set_password(f"{random.randint(0,2000)}")
         user.save()
         Agent.objects.create(
             user=user,
             organization=self.request.user.userprofile
         )
         send_mail(
             subject="An Agent has been created",
             message="Please log into your agent account",
             from_email="Admin@admin.com",
             recipient_list=["isorganizor@gmail.com"]
         )
         return super(AgentCreateView,self).form_valid(form)
     
class AgentDetailView(OrganizorAndLoginRequiredMixin,generic.DetailView):
    template_name="agents/agent_detail.html"
    def get_queryset(self):
        organization=self.request.user.userprofile
        return Agent.objects.filter(organization=organization)
    context_object_name="agents"
   

class AgentUpdateView(OrganizorAndLoginRequiredMixin,generic.UpdateView):
    template_name="agents/agent_update.html"
    form_class=AgentCreateForm
    context_object_name="agents"
    
    def get_queryset(self):
        user=self.request.user
        
        return Agent.objects.filter(organization=user.userprofile)
    
    def get_success_url(self):
        return reverse("agents:agent_list")
    
class AgentDeleteView(OrganizorAndLoginRequiredMixin,generic.DeleteView):
    template_name="agents/agent_delete.html"
    def get_queryset(self):
        organization=self.request.user.userprofile
        return Agent.objects.filter(organization=organization)
    context_object_name="agents"
    
    def get_success_url(self):
        return reverse("agents:agent_list")
 

    