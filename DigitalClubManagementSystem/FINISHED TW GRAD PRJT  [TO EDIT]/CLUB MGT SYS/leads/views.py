from typing import Any
from django.shortcuts import render,redirect,reverse,get_object_or_404
from django.urls import reverse_lazy
from django.core.mail import send_mail
from django.http import HttpResponse,JsonResponse,Http404
from .models import *
from .forms import (LeadForm,LeadModelForm,UniqueUserCreationFrom,AgentCreationForm,CategoryModelForm,
                   ClubLeaderModelForm,ClubMemberModelForm,ClubLeaderCreationForm,AssignClubLeaderForm,
                   ClubMemberCreationForm,ClubModelForm,ClubCreationForm,ClubApprovalForm,EventModelForm,
                   EventCreationForm,EventApprovalForm,EventRegistrationForm,EventFeedbackForm,
                   MembershipRequestForm,MembershipRequestProcessForm,ClubAnnouncementForm,
                   EventSearchForm,ClubSearchForm,AttendanceForm,AssignLeaderToClubForm,StudentSignupForm,
                   PromoteMemberToLeaderForm,ActivityCenterStaffSignupForm,ClubLeaderSignupForm,
                   SupportTicketForm, MemberMessageForm, MemberRemovalForm, MemberReplyForm)
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.contrib.auth import authenticate, login
from django.views import generic, View
from django.views.generic import TemplateView, ListView
from agents.mixin import OrganizorAndLoginRequiredMixin, ActivityCenterStaffRequiredMixin, ClubLeaderRequiredMixin, SupremeAdminRequiredMixin
from .mixin import ClubLeaderAndLoginRequiredMixin, ClubManagerAndLoginRequiredMixin
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q,Count,Sum, F
import random
from datetime import timedelta
# Create your views here.

class CustomLoginView(DjangoLoginView):
    """Custom login view that handles different user role authentication"""
    
    def form_valid(self, form):
        """Override form_valid to check admin access when admin parameter is present"""
        # Check if this is an admin login attempt
        is_admin_login = self.request.GET.get('admin') == 'true'
        is_leader_login = self.request.GET.get('leader') == 'true'
        
        if is_admin_login:
            # For admin login, verify the user is actually Activity Center Staff
            user = form.get_user()
            if not user.is_activity_center_staff:
                # User is not an admin, show error and don't log them in
                messages.error(
                    self.request, 
                    "Access Denied: This area is restricted to Activity Center Staff only. "
                    "Please contact your system administrator if you believe this is an error."
                )
                return self.form_invalid(form)
            else:
                # User is an admin, proceed with login
                messages.success(
                    self.request,
                    f"Welcome back, Activity Center Staff {user.get_full_name() or user.username}!"
                )
        elif is_leader_login:
            # For club leader login, verify the user is actually a Club Leader
            user = form.get_user()
            if not user.is_club_leader:
                # User is not a club leader, show error and don't log them in
                messages.error(
                    self.request, 
                    "Access Denied: This area is restricted to Club Leaders only. "
                    "Please contact your system administrator if you believe this is an error."
                )
                return self.form_invalid(form)
            else:
                # User is a club leader, proceed with login
                messages.success(
                    self.request,
                    f"Welcome back, Club Leader {user.get_full_name() or user.username}!"
                )
        
        # Proceed with normal login
        return super().form_valid(form)
    
    def get_success_url(self):
        """Redirect to appropriate dashboard based on user type"""
        user = self.request.user
        
        # Check if this was an admin login
        is_admin_login = self.request.GET.get('admin') == 'true'
        is_leader_login = self.request.GET.get('leader') == 'true'
        
        if is_admin_login and user.is_activity_center_staff:
            # Check if user is Supreme Admin
            if user.is_supreme_admin or user.is_superuser:
                return reverse('leads:supreme_admin_landing')
            else:
                # Regular Activity Center Staff
                return reverse('leads:admin_dashboard')
        elif is_leader_login and user.is_club_leader:
            # Club leader - redirect to club management dashboard
            return reverse('leads:club_leader_dashboard')
        elif user.is_activity_center_staff:
            # Check if user is Supreme Admin
            if user.is_supreme_admin or user.is_superuser:
                return reverse('leads:supreme_admin_landing')
            else:
                # Regular Activity Center Staff
                return reverse('leads:admin_dashboard')
        elif user.is_club_leader:
            # Club leader - redirect to club management dashboard
            return reverse('leads:club_leader_dashboard')
        else:
            # Regular student
            return reverse('leads:student_dashboard')

class LandingPageView(generic.TemplateView):
    template_name="landing.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get featured clubs (approved clubs with most members)
        featured_clubs = Club.objects.filter(status='approved').annotate(
            member_count_annotated=Count('clubmember')
        ).order_by('-member_count_annotated')[:6]
        
        # Get upcoming events for preview (only public approved events)
        upcoming_events = Event.objects.filter(
            status='approved',
            is_public=True,
            date_time__gte=timezone.now()
        ).select_related('club').order_by('date_time')[:6]
        
        # Get total events count for encouraging login
        total_public_events = Event.objects.filter(
            status='approved',
            is_public=True
        ).count()
        
        # Get statistics
        total_clubs = Club.objects.filter(status='approved').count()
        total_members = ClubMember.objects.filter(status='approved').count()
        total_events = Event.objects.filter(status='approved').count()
        
        context.update({
            'featured_clubs': featured_clubs,
            'upcoming_events': upcoming_events,
            'total_public_events': total_public_events,
            'total_clubs': total_clubs,
            'total_members': total_members,
            'total_events': total_events,
        })
        
        return context
    
class LeadListView(LoginRequiredMixin,generic.ListView):
    template_name="leads/lead_list.html"
    context_object_name = "clubs"
    paginate_by = 12

    
    def get_queryset(self):
        
        user=self.request.user 
        
        if user.is_activity_center_staff:  # Activity Center Staff see all clubs
            queryset=Club.objects.filter(organization=user.userprofile).select_related('leader__user', 'created_by', 'approved_by')
        else:
            # For club leaders, show clubs they created or lead
            if hasattr(user, 'clubleader'):
                queryset=Club.objects.filter(
                    Q(created_by=user) | Q(leader=user.clubleader)
                ).select_related('leader__user', 'created_by', 'approved_by')
            else:
                queryset=Club.objects.filter(created_by=user).select_related('leader__user', 'created_by', 'approved_by')
        
        return queryset
    
    def get_context_data(self,**kwargs):
        context=super(LeadListView,self).get_context_data(**kwargs)
        user=self.request.user
        
        if user.is_activity_center_staff or user.is_activity_center_staff:
            # Get all clubs for statistics
            all_clubs = Club.objects.filter(organization=user.userprofile)
            pending_clubs = all_clubs.filter(status='pending')
            
            # Get club statistics
            total_clubs = all_clubs.count()
            approved_clubs = all_clubs.filter(status='approved').count()
            pending_clubs_count = pending_clubs.count()
            clubs_with_leaders = all_clubs.filter(leader__isnull=False).count()
            clubs_without_leaders = all_clubs.filter(leader__isnull=True).count()
            
            # Get leader statistics
            from .models import ClubLeader
            total_leaders = ClubLeader.objects.filter(organization=user.userprofile).count()
            leaders_with_clubs = ClubLeader.objects.filter(organization=user.userprofile, led_club__isnull=False).count()
            leaders_without_clubs = total_leaders - leaders_with_clubs
            
            context.update({
                "pending_clubs": pending_clubs,
                "total_clubs": total_clubs,
                "approved_clubs": approved_clubs,
                "pending_clubs_count": pending_clubs_count,
                "clubs_with_leaders": clubs_with_leaders,
                "clubs_without_leaders": clubs_without_leaders,
                "total_leaders": total_leaders,
                "leaders_with_clubs": leaders_with_clubs,
                "leaders_without_clubs": leaders_without_clubs,
            })
        else:
            # For club leaders, get basic statistics for their clubs
            user_clubs = self.get_queryset()
            total_clubs = user_clubs.count()
            approved_clubs = user_clubs.filter(status='approved').count()
            pending_clubs_count = user_clubs.filter(status='pending').count()
            
            context.update({
                "total_clubs": total_clubs,
                "approved_clubs": approved_clubs,
                "pending_clubs_count": pending_clubs_count,
            })
            
        return context
    
    # specify output of list to be userlogged in
    # def get_queryset(self):
    #     agent=self.request.user.agent
    #     return Label.objects.filter(agent=agent)
    
    #[% can customize the context variable from default object_list to leads via context_object_name="leads" %]
    
class LeadDetailView(LoginRequiredMixin,generic.DetailView):
    template_name="leads/lead_detail.html"
    
    def get_context_data(self,**kwargs):
        context=super(LeadDetailView,self).get_context_data(**kwargs)
        user=self.request.user
        club = self.get_object()
        
        # Add additional context for club details
        context.update({
            "member_count": club.member_count,
            "event_count": club.event_count,
        })
        return context
    
    def get_queryset(self):
        
        user=self.request.user
        
        if user.is_activity_center_staff:
            queryset=Club.objects.filter(organization=user.userprofile)
        else:
            # For club leaders, show clubs they created or lead
            if hasattr(user, 'clubleader'):
                queryset=Club.objects.filter(
                    Q(created_by=user) | Q(leader=user.clubleader)
                )
            else:
                queryset=Club.objects.filter(created_by=user)
            
        return queryset
    context_object_name="leads"

class LeadCreateView(LoginRequiredMixin,generic.CreateView):
    template_name = "leads/lead_create.html"
    form_class = ClubCreationForm
    
    def get_success_url(self):
        return reverse("leads:lead_list")
    
    def form_valid(self,form):
        club=form.save(commit=False)
        club.organization=self.request.user.userprofile
        club.created_by=self.request.user
        club.status='pending'  # New clubs need approval
        club.save()
        
        messages.success(self.request, f"Club '{club.name}' has been submitted for approval!")
        
        # Send notification email to admins
        send_mail(
            subject=f"New Club Application: {club.name}",
            message=f"A new club '{club.name}' has been submitted for approval by {self.request.user.get_full_name() or self.request.user.username}.",
            from_email="clubs@university.edu",
            recipient_list=["admin@university.edu"]
        )
        return super(LeadCreateView,self).form_valid(form)

class LeadUpdateView(LoginRequiredMixin,generic.UpdateView):
    template_name="leads/leads_update.html"
    form_class=ClubModelForm
    context_object_name="club"
    
    def get_queryset(self):
        user=self.request.user
        
        if user.is_activity_center_staff:
            return Club.objects.filter(organization=user.userprofile)
        else:
            # For club leaders, allow updating clubs they created or lead
            if hasattr(user, 'clubleader'):
                return Club.objects.filter(
                    Q(created_by=user) | Q(leader=user.clubleader)
                )
            else:
                return Club.objects.filter(created_by=user)
    
    def get_success_url(self):
        return reverse("leads:lead_list")
    
class LeadDeleteView(LoginRequiredMixin,generic.DeleteView):
    template_name="leads/lead_delete.html"
    
    def get_queryset(self):
        user=self.request.user
        
        if user.is_activity_center_staff:
            return Club.objects.filter(organization=user.userprofile)
        else:
            # For club leaders, allow deleting clubs they created
            return Club.objects.filter(created_by=user)

    def get_success_url(self):
        return reverse("leads:lead_list")
    
class AssignAgentView(OrganizorAndLoginRequiredMixin,generic.FormView):
    template_name="leads/assign_agent.html"
    form_class=AgentCreationForm
    
    def get_form_kwargs(self,**kwargs):
        kwargs=super(AssignAgentView,self).get_form_kwargs(**kwargs)
        kwargs.update({
            "request":self.request
        })
        return kwargs
    
    def get_success_url(self):
        return reverse("leads:lead_list")
    
    def form_valid(self,form):
        agent=form.cleaned_data["agent"]
        lead=Label.objects.get(id=self.kwargs["pk"])
        lead.agent=agent
        lead.save()
        return super(AssignAgentView,self).form_valid(form)
    
class CategoryCreateView(OrganizorAndLoginRequiredMixin,generic.CreateView):
    template_name = "leads/category_create.html"
    form_class = CategoryModelForm
    
    def get_success_url(self):
        return reverse("leads:category_list")
    
    def form_valid(self,form):
        #TO DO EMAILS
        category=form.save(commit=False)
        category.organization=self.request.user.userprofile
        category.save()
        send_mail(
            subject="To create a new category",
            message="Go to site to see our new category",
            from_email="leads@leads.com",
            recipient_list=["user@user.com"]
                  )
        return super(CategoryCreateView,self).form_valid(form)
    
class CategoryUpdateView(OrganizorAndLoginRequiredMixin,generic.UpdateView):
    template_name="leads/category_update.html"
    form_class=CategoryModelForm
    context_object_name="category"
    
    def get_queryset(self):
        user=self.request.user
        
        return Category.objects.filter(organization=user.userprofile)
    
    def get_success_url(self):
        return reverse("leads:category_list")
    
class CategoryDeleteView(OrganizorAndLoginRequiredMixin,generic.DeleteView):
    template_name="leads/category_delete.html"
    
    def get_queryset(self):
        
        user=self.request.user
        return Category.objects.filter(organization=user.userprofile)

    
    def get_success_url(self):
        return reverse("leads:category_list")
    
    

class CategoryList(LoginRequiredMixin,generic.ListView):
    template_name="leads/category_list.html" 
    
    def get_context_data(self,**kwargs):
        context=super(CategoryList,self).get_context_data(**kwargs)
        user=self.request.user
        if user.is_activity_center_staff:
            queryset=Label.objects.filter(organization=user.userprofile)
        else:
            queryset=Label.objects.filter(organization=user.agent.organization)
        
        context.update({
            "unassigned_leads_count":queryset.filter(category__isnull=True).count(),#UNCOMMENT LEADCOUNT TO SEE EFFECT
            "unassigned_lead":queryset.filter(category__isnull=True),
            "assigned_lead":queryset.filter(category__isnull=False)
        })
        return context
        
    def get_queryset(self):
          user=self.request.user
          if user.is_activity_center_staff:
              queryset=Category.objects.filter(organization=user.userprofile)
          else:
              queryset=Category.objects.filter(user.agent.organization)
          return queryset
      
    context_object_name="category_list"
    
class CategoryDetailView(LoginRequiredMixin,generic.DetailView):
    template_name="leads/category_detail.html"
    context_object_name="category_detail"
    
    def get_context_data(self, **kwargs):
        context=super(CategoryDetailView,self).get_context_data(**kwargs)
        leads=self.get_object().leads.all()#self.get_object().label_set.all()/leads(anyname)=Label.objects.filter(category=self.get.object())
        context.update({
            "leads":leads
        })
        return context
    
    def get_queryset(self):
        user=self.request.user
        if user.is_activity_center_staff:
            queryset=Category.objects.filter(organization=user.userprofile)
        else:
            queryset=Category.objects.filter(organization=user.agent.organization)
            
        return queryset
    
class SignUpView(generic.CreateView):
    template_name='registration/signup.html'
    form_class= UniqueUserCreationFrom
    def get_success_url(self):
        return reverse("login")

#------------------------------------SECOND PHASE DEV [USING FUNCTION BASED VIEWS INSTEAD OF CLASS/GENERIC BASED VIEWS]------------------------------------#
def landing_page(request):
    return render(request,"landing.html")

def lead_list(request):
   # return HttpResponse("Wellkomme,wie gehts")
   #return render(request,"leads/test_page.html")
   leads=Label.objects.all()
   context={
       "leads":leads
   }
   return render(request,"leads/lead_list.html",context)

def leads_detail(request,pk):
    leads=Label.objects.get(id=pk)
    context={
        "leads":leads
    }
    return render(request,"leads/lead_detail.html",context)

def leads_create(request):
    #print (request.POST)
    forms=LeadModelForm()
    if request.method=="POST":
        print("Receiving a Post")
        forms=LeadModelForm(request.POST)
        if forms.is_valid():
            print("Form is validated")
            forms.save()  
            print("Lead has been created")
            return redirect("/leads")
                
              
    context={
        "forms":forms
    }
    return render(request , "leads/lead_create.html",context)

def leads_update(request,pk):
    leads=Label.objects.get(id=pk)
    forms=LeadModelForm(instance=leads)
    context={
        "leads":leads,
        "forms":forms
    }
    if request.method=="POST":
        forms=LeadModelForm(request.POST,instance=leads )
        if forms.is_valid:
            forms.save()
            return redirect("/leads")
    return render(request,"leads/leads_update.html",context)

def leads_delete(request,pk):
    leads=Label.objects.get(id=pk)
    leads.delete()
    return redirect("/leads") 

#------------------------------------/SECOND PHASE DEV [USING FUNCTION BASED VIEWS INSTEAD OF CLASS/GENERIC BASED VIEWS]------------------------------------#


#------------------------------------FIRST PHASE DEV [USING FROM INSTEAD OF MODELFORM]------------------------------------#
# def leads_update(request,pk):
#     leads=Label.objects.get(id=pk)
#     forms=LeadForm()
#     if request.method=="POST":
#         print("Receiving a Post")
#         forms=LeadForm(request.POST)
#         if forms.is_valid():
#             print("Form is validated")
#             first_name = forms.cleaned_data['first_name']
#             last_name = forms.cleaned_data['last_name']
#             source=forms.cleaned_data['source']
#             agent=Agent.objects.first()       
#             leads.first_name=first_name,
#             leads.last_name=last_name,
#             leads.source=source,
#             leads.agent=agent  
            
#             leads.save()
#             print("Lead has been created")
#             return redirect("/leads")
                
              
#     context={
#         "forms":forms,
#         "leads":leads
#     }
#     return render(request, "leads/leads_update.html",context)


# def leads_create(request):
#     print (request.POST)
    # forms=LeadForm()
    # if request.method=="POST":
    #     print("Receiving a Post")
    #     forms=LeadForm(request.POST)
    #     if forms.is_valid():
    #         print("Form is validated")
    #         print(forms.cleaned_data)
    #         first_name = forms.cleaned_data['first_name']
    #         last_name = forms.cleaned_data['last_name']
    #         age= forms.cleaned_data['age']
    #         phone_number=forms.cleaned_data['phone_number']
    #         source=forms.cleaned_data['source']
    #         profile_picture=forms.cleaned_data['profile_picture']
    #         special_files=forms.cleaned_data['special_files']
    #         agent=Agent.objects.first()
    #         Label.objects.create(
    #             first_name=first_name,
    #             last_name=last_name,
    #             age=age,
    #             phone_number=phone_number,
    #             source=source,
    #             profile_picture=profile_picture,
    #             special_files=special_files,
    #             agent=agent  
    #         )
    #         print("Lead has been created")
    #         return redirect("/leads")
                
              
    # context={
    #     "forms":forms
    # }
#     return render(request , "leads/lead_create.html",context)
#------------------------------------/FIRST PHASE DEV [USING FROM INSTEAD OF MODELFORM]------------------------------------#

class ClubMemberListView(LoginRequiredMixin, generic.ListView):
    template_name = "leads/club_member_list.html"
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_activity_center_staff:
            queryset = ClubMember.objects.filter(organization=user.userprofile)
        elif user.is_club_leader:
            queryset = ClubMember.objects.filter(club_leader__user=user)
        else:
            queryset = ClubMember.objects.none()
            
        return queryset

class ClubMemberDetailView(LoginRequiredMixin, generic.DetailView):
    template_name = "leads/club_member_detail.html"
    context_object_name = "member"
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_activity_center_staff:
            queryset = ClubMember.objects.filter(organization=user.userprofile)
        elif user.is_club_leader:
            queryset = ClubMember.objects.filter(club_leader__user=user)
        else:
            queryset = ClubMember.objects.none()
            
        return queryset

class ClubMemberCreateView(OrganizorAndLoginRequiredMixin, generic.FormView):
    template_name = "leads/club_member_create.html"
    form_class = ClubMemberCreationForm
    
    def get_form_kwargs(self, **kwargs):
        kwargs = super(ClubMemberCreateView, self).get_form_kwargs(**kwargs)
        kwargs.update({
            "request": self.request
        })
        return kwargs
    
    def get_success_url(self):
        return reverse("leads:club_member_list")
    
    def form_valid(self, form):
        email = form.cleaned_data["email"]
        username = form.cleaned_data["username"]
        club_leader = form.cleaned_data.get("club_leader")
        
        user = User.objects.create(
            username=username,
            email=email,
            is_club_member=True,
            is_agent=False,
            is_club_leader=False,
            is_activity_center_staff=False
        )
        user.set_password(f"{random.randint(0,2000)}")
        user.save()
        
        ClubMember.objects.create(
            user=user,
            organization=self.request.user.userprofile,
            club_leader=club_leader
        )
        
        send_mail(
            subject="Club Member Account Created",
            message="Your club member account has been created. Please log in.",
            from_email="admin@clubmgmt.com",
            recipient_list=[email]
        )
        
        return super(ClubMemberCreateView, self).form_valid(form)

class ClubMemberUpdateView(OrganizorAndLoginRequiredMixin, generic.UpdateView):
    template_name = "leads/club_member_update.html"
    form_class = ClubMemberModelForm
    context_object_name = "member"
    
    def get_queryset(self):
        user = self.request.user
        return ClubMember.objects.filter(organization=user.userprofile)
    
    def get_success_url(self):
        return reverse("leads:club_member_list")

class ClubMemberDeleteView(OrganizorAndLoginRequiredMixin, generic.DeleteView):
    template_name = "leads/club_member_delete.html"
    context_object_name = "member"
    
    def get_queryset(self):
        user = self.request.user
        return ClubMember.objects.filter(organization=user.userprofile)
    
    def get_success_url(self):
        return reverse("leads:club_member_list")

class ClubLeaderListView(OrganizorAndLoginRequiredMixin, generic.ListView):
    template_name = "leads/club_leader_list.html"
    context_object_name = "leaders"
    paginate_by = 12
    
    def get_queryset(self):
        return ClubLeader.objects.filter(
            organization=self.request.user.userprofile
        ).select_related('user', 'club').order_by('-user__date_joined')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get statistics
        total_leaders = ClubLeader.objects.filter(organization=self.request.user.userprofile).count()
        leaders_with_clubs = ClubLeader.objects.filter(
            organization=self.request.user.userprofile,
            club__isnull=False
        ).count()
        leaders_without_clubs = total_leaders - leaders_with_clubs
        
        # Get clubs that need leaders
        clubs_without_leaders = Club.objects.filter(
            organization=self.request.user.userprofile,
            status='approved',
            clubleader__isnull=True
        ).count()
        
        context.update({
            'total_leaders': total_leaders,
            'leaders_with_clubs': leaders_with_clubs,
            'leaders_without_clubs': leaders_without_clubs,
            'clubs_without_leaders': clubs_without_leaders,
        })
        
        return context

class ClubLeaderDetailView(OrganizorAndLoginRequiredMixin, generic.DetailView):
    template_name = "leads/club_leader_detail.html"
    context_object_name = "leader"
    
    def get_queryset(self):
        user = self.request.user
        return ClubLeader.objects.filter(organization=self.request.user.userprofile)

class ClubLeaderCreateView(SupremeAdminRequiredMixin, generic.FormView):
    template_name = "leads/club_leader_create.html"
    form_class = ClubLeaderCreationForm
    
    def get_form_kwargs(self, **kwargs):
        kwargs = super(ClubLeaderCreateView, self).get_form_kwargs(**kwargs)
        kwargs.update({
            "request": self.request
        })
        return kwargs
    
    def get_success_url(self):
        return reverse("leads:club_leader_list")
    
    def form_valid(self, form):
        import string
        import secrets
        
        email = form.cleaned_data["email"]
        username = form.cleaned_data["username"]
        first_name = form.cleaned_data["first_name"]
        last_name = form.cleaned_data["last_name"]
        club = form.cleaned_data.get("club")
        
        # Generate a secure random password
        password_length = 12
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        random_password = ''.join(secrets.choice(alphabet) for i in range(password_length))
        
        # Create the user
        user = User.objects.create(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            is_club_leader=True,
            is_agent=False,
            is_club_member=False,
            is_activity_center_staff=False
        )
        user.set_password(random_password)
        user.save()
        
        # Create ClubLeader record
        club_leader = ClubLeader.objects.create(
            user=user,
            organization=self.request.user.userprofile,
            club=club
        )
        
        # If a club was assigned, update the club's leader
        if club:
            club.leader = club_leader
            club.save()
        
        # Send comprehensive email with login credentials
        try:
            send_mail(
                subject="🎉 Club Leader Account Created - Login Credentials",
                message=f"""
Dear {first_name} {last_name},

Welcome to the Club Management System! Your Club Leader account has been successfully created by the Supreme Administrator.

🔐 LOGIN CREDENTIALS:
• Username: {username}
• Password: {random_password}
• Email: {email}

🌐 LOGIN INSTRUCTIONS:
1. Visit the Club Leader Login Portal: [Your Website URL]/login/?leader=true
2. Use the credentials above to log in
3. You will be redirected to your Club Leader Dashboard

{f'🏢 ASSIGNED CLUB: {club.name}' if club else '📋 CLUB ASSIGNMENT: You have not been assigned to a specific club yet. The Supreme Administrator may assign you to a club later.'}

🎯 YOUR RESPONSIBILITIES AS A CLUB LEADER:
• Request new club creation (requires Supreme Admin approval)
• Request event creation for your assigned clubs (requires Supreme Admin approval)
• Manage club member requests and communications
• Maintain club profiles and information
• Coordinate with the Supreme Administrator for major decisions

⚠️ IMPORTANT SECURITY NOTES:
• Please change your password after your first login
• Keep your login credentials secure and confidential
• Contact the Supreme Administrator if you experience any login issues

📞 SUPPORT:
If you need assistance or have questions, please contact the Supreme Administrator.

Welcome to the team!

Best regards,
Supreme Administrator
Activity Center Management System
                """.strip(),
                from_email="admin@clubmgmt.com",
                recipient_list=[email],
                fail_silently=False
            )
            
            messages.success(
                self.request, 
                f"✅ Club Leader account created successfully! "
                f"Login credentials have been sent to {email}. "
                f"Generated password: {random_password} (Please share this securely with the new leader)"
            )
            
        except Exception as e:
            messages.warning(
                self.request, 
                f"Club Leader account created successfully, but email notification failed. "
                f"Please manually share these credentials with {first_name} {last_name}: "
                f"Username: {username}, Password: {random_password}"
            )
        
        return super(ClubLeaderCreateView, self).form_valid(form)

class ClubLeaderUpdateView(OrganizorAndLoginRequiredMixin, generic.UpdateView):
    template_name = "leads/club_leader_update.html"
    form_class = ClubLeaderModelForm
    context_object_name = "leader"
    
    def get_queryset(self):
        user = self.request.user
        return ClubLeader.objects.filter(organization=self.request.user.userprofile)
    
    def get_success_url(self):
        return reverse("leads:club_leader_list")

class ClubLeaderDeleteView(OrganizorAndLoginRequiredMixin, generic.DeleteView):
    template_name = "leads/club_leader_delete.html"
    context_object_name = "leader"
    
    def get_queryset(self):
        user = self.request.user
        return ClubLeader.objects.filter(organization=self.request.user.userprofile)
    
    def get_success_url(self):
        return reverse("leads:club_leader_list")

class AssignClubLeaderView(OrganizorAndLoginRequiredMixin, generic.FormView):
    template_name = "leads/assign_club_leader.html"
    form_class = AssignClubLeaderForm
    
    def get_form_kwargs(self, **kwargs):
        kwargs = super(AssignClubLeaderView, self).get_form_kwargs(**kwargs)
        kwargs.update({
            "request": self.request
        })
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club = get_object_or_404(Club, pk=self.kwargs['pk'], organization=self.request.user.userprofile)
        context['club'] = club
        return context
    
    def get_success_url(self):
        return reverse("leads:lead_list")
    
    def form_valid(self, form):
        leader = form.cleaned_data["leader"]
        club = get_object_or_404(Club, pk=self.kwargs['pk'], organization=self.request.user.userprofile)
        
        # Assign the leader to the club
        club.leader = leader
        club.save()
        
        messages.success(self.request, f"Leader {leader.user.get_full_name() or leader.user.username} has been assigned to {club.name}!")
        return super(AssignClubLeaderView, self).form_valid(form)

# ================================ EVENT MANAGEMENT VIEWS ================================

# Club Directory Views (For Students/Users)
class ClubDirectoryView(LoginRequiredMixin, generic.ListView):
    template_name = "leads/club_directory.html"
    context_object_name = "clubs"
    paginate_by = 12
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_activity_center_staff:
            # Admins see all clubs
            queryset = Club.objects.all()
        elif user.is_club_leader:
            # Club leaders see ONLY clubs they have authority over (clubs they lead)
            if hasattr(user, 'clubleader'):
                managed_clubs = Club.objects.filter(leader=user.clubleader)
            else:
                managed_clubs = Club.objects.none()
            
            created_clubs = Club.objects.filter(created_by=user)
            queryset = (managed_clubs | created_clubs).distinct()
        else:
            # Students see only approved clubs (for discovery and application)
            queryset = Club.objects.filter(status='approved')
        
        search_form = ClubSearchForm(self.request.GET)
        
        if search_form.is_valid():
            search = search_form.cleaned_data.get('search')
            if search:
                queryset = queryset.filter(
                    Q(name__icontains=search) | 
                    Q(description__icontains=search) |
                    Q(mission_statement__icontains=search)
                )
        
        # Annotate with accurate member counts (excluding club leaders) and event counts
        # Only count approved members who are not the club leader
        return queryset.annotate(
            total_members=Count(
                'clubmember', 
                filter=Q(clubmember__status='approved')
            ),
            active_events_count=Count('event', filter=Q(event__status='approved'))
        ).order_by('name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = ClubSearchForm(self.request.GET)
        
        # Calculate corrected member counts for all clubs (excluding club leaders)
        clubs = context['clubs']
        for club in clubs:
            club.corrected_member_count = club.total_members
            if club.leader and club.leader.user:
                # Check if the club leader is also counted as a ClubMember
                if ClubMember.objects.filter(
                    club=club, 
                    user=club.leader.user, 
                    status='approved'
                ).exists():
                    club.corrected_member_count -= 1  # Exclude the leader from member count
        
        # Calculate totals for all user types (including non-authenticated users)
        total_corrected_members_count = sum(club.corrected_member_count for club in clubs)
        total_club_events_count = sum(club.active_events_count for club in clubs)
        
        context['total_corrected_members_count'] = total_corrected_members_count
        context['total_club_events_count'] = total_club_events_count
        
        # Add membership status for each club based on user type
        if self.request.user.is_authenticated:
            user = self.request.user
            
            # Calculate accurate statistics for club leaders using corrected member counts
            if user.is_club_leader:
                # Use the corrected member counts
                total_members_count = sum(club.corrected_member_count for club in clubs)
                total_events_count = sum(club.active_events_count for club in clubs)
                
                context['total_members_count'] = total_members_count
                context['total_events_count'] = total_events_count
            elif not (user.is_activity_center_staff):
                # For students, calculate statistics from clubs they are members of
                student_clubs = []
                student_total_members = 0
                student_total_events = 0
                
                for club in clubs:
                    try:
                        membership = ClubMember.objects.get(user=user, club=club)
                        if membership.status == 'approved':
                            student_clubs.append(club)
                            student_total_members += club.corrected_member_count
                            student_total_events += club.active_events_count
                    except ClubMember.DoesNotExist:
                        pass
                
                context['student_clubs_count'] = len(student_clubs)
                context['student_total_members'] = student_total_members
                context['student_total_events'] = student_total_events
                context['student_clubs'] = student_clubs
        
            # Calculate totals for all user types (including non-club leaders)
            total_corrected_members_count = sum(club.corrected_member_count for club in clubs)
            total_club_events_count = sum(club.active_events_count for club in clubs)
            
            context['total_corrected_members_count'] = total_corrected_members_count
            context['total_club_events_count'] = total_club_events_count
        
        for club in clubs:
            # Initialize default values
            club.user_membership_status = None
            club.is_member = False
            club.has_pending_request = False
            club.is_leader = False
            club.can_request_membership = False
            
            if user.is_activity_center_staff:
                # Admins don't need membership options
                club.can_request_membership = False
            elif user.is_club_leader:
                # For club leaders, check if this user is the leader of this club
                if hasattr(user, 'clubleader') and club.leader == user.clubleader:
                    club.is_leader = True
                    club.can_request_membership = False
                elif club.created_by == user:
                    club.is_leader = True
                    club.can_request_membership = False
                else:
                    # This shouldn't happen since club leaders only see their own clubs
                    # But just in case, set as not leader
                    club.is_leader = False
                    club.can_request_membership = False
            else:
                # Regular students
                try:
                    membership = ClubMember.objects.get(user=user, club=club)
                    club.user_membership_status = membership.status
                    club.is_member = membership.status == 'approved'
                except ClubMember.DoesNotExist:
                    # Check for membership requests
                    try:
                        membership_request = MembershipRequest.objects.get(user=user, club=club)
                        if membership_request.status == 'pending':
                            club.has_pending_request = True
                        elif membership_request.status == 'rejected':
                            club.user_membership_status = 'rejected'
                    except MembershipRequest.DoesNotExist:
                        pass
                    
                    # Students can request membership if not already member/pending
                    club.can_request_membership = not club.is_member and not club.has_pending_request
        
        return context

class ClubDetailView(LoginRequiredMixin, generic.DetailView):
    template_name = "leads/club_detail.html"
    context_object_name = "club"
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_activity_center_staff:
            # Admins can see all clubs
            return Club.objects.all()
        elif user.is_club_leader:
            # Club leaders can only see clubs they have authority over
            if hasattr(user, 'clubleader'):
                managed_clubs = Club.objects.filter(leader=user.clubleader)
            else:
                managed_clubs = Club.objects.none()
            
            created_clubs = Club.objects.filter(created_by=user)
            return (managed_clubs | created_clubs).distinct()
        else:
            # Students can only see approved clubs
            return Club.objects.filter(status='approved')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club = self.get_object()
        user = self.request.user
        
        # Initialize default values
        has_pending_request = False
        is_member = False
        membership_status = None
        is_leader = False
        can_request_membership = False
        can_view_details = False
        
        if user.is_authenticated:
            if user.is_activity_center_staff:
                # Admins can view all details but don't need membership options
                can_view_details = True
                can_request_membership = False
            elif user.is_club_leader:
                # Check if this user is the leader of this club
                if hasattr(user, 'clubleader') and club.leader == user.clubleader:
                    is_leader = True
                    can_view_details = True
                    can_request_membership = False
                elif club.created_by == user:
                    is_leader = True
                    can_view_details = True
                    can_request_membership = False
                else:
                    # This shouldn't happen since club leaders only see their own clubs
                    # But if it does, deny access
                    is_leader = False
                    can_view_details = False
                    can_request_membership = False
            else:
                # Regular students
                try:
                    membership = ClubMember.objects.get(user=user, club=club)
                    is_member = membership.status == 'approved'
                    membership_status = membership.status
                    can_view_details = is_member
                except ClubMember.DoesNotExist:
                    # Check for pending membership requests
                    try:
                        membership_request = MembershipRequest.objects.get(user=user, club=club)
                        membership_status = membership_request.status
                        has_pending_request = membership_request.status == 'pending'
                    except MembershipRequest.DoesNotExist:
                        membership_status = None
                
                # Students can request membership if not already member/pending
                can_request_membership = not is_member and not has_pending_request
        
        # Get upcoming events based on authentication status and access level
        if can_view_details or is_leader:
            # Members and leaders see more events (up to 8)
            upcoming_events = Event.objects.filter(
                club=club, 
                status='approved',
                date_time__gte=timezone.now()
            ).order_by('date_time')[:8]
            
            # Show total count for "View All Events" link
            total_events_count = Event.objects.filter(
                club=club, 
                status='approved'
            ).count()
        elif user.is_authenticated:
            # Authenticated non-members see limited events (up to 5)
            upcoming_events = Event.objects.filter(
                club=club, 
                status='approved',
                is_public=True,
                date_time__gte=timezone.now()
            ).order_by('date_time')[:5]
            
            total_events_count = Event.objects.filter(
                club=club, 
                status='approved',
                is_public=True
            ).count()
        else:
            # Non-authenticated users see limited preview (only 3 events)
            upcoming_events = Event.objects.filter(
                club=club, 
                status='approved',
                is_public=True,
                date_time__gte=timezone.now()
            ).order_by('date_time')[:3]
            
            # Show total count to encourage login
            total_events_count = Event.objects.filter(
                club=club, 
                status='approved',
                is_public=True
            ).count()
        
        # Get recent announcements based on access level
        if can_view_details or is_leader:
            # Members and leaders see all announcements
            announcements = ClubAnnouncement.objects.filter(
                club=club,
                target_audience__in=['all', 'members']
            ).order_by('-created_date')[:5]
        else:
            # Non-members see only public announcements
            announcements = ClubAnnouncement.objects.filter(
                club=club,
                target_audience='all'
            ).order_by('-created_date')[:3]
        
        context.update({
            'has_pending_request': has_pending_request,
            'is_member': is_member,
            'membership_status': membership_status,
            'is_leader': is_leader,
            'upcoming_events': upcoming_events,
            'total_events_count': total_events_count,
            'announcements': announcements,
            'member_count': club.clubmember_set.filter(status='approved').exclude(
                user=club.leader.user if club.leader else None
            ).count(),
            'can_request_membership': can_request_membership,
            'can_view_details': can_view_details,
        })
        return context

# Event Calendar Views
class EventCalendarView(LoginRequiredMixin, generic.ListView):
    template_name = "leads/event_calendar.html"
    context_object_name = "events"
    paginate_by = 20
    
    def get_queryset(self):
        """Show events based on user type and authority - filtered by calendar month"""
        user = self.request.user
        
        # Get current calendar month/year from URL parameters
        from datetime import date
        today = date.today()
        current_month = int(self.request.GET.get('month', today.month))
        current_year = int(self.request.GET.get('year', today.year))
        show_all = self.request.GET.get('show_all', 'false').lower() == 'true'
        
        if user.is_activity_center_staff:
            # Admins see all approved events (authorized by Supreme Admin)
            queryset = Event.objects.filter(
                status='approved',
                date_time__gte=timezone.now()
            ).select_related('club', 'approved_by').order_by('date_time')
        elif user.is_club_leader:
            # Club leaders see only events from clubs they have authority over
            if hasattr(user, 'clubleader'):
                managed_clubs = Club.objects.filter(leader=user.clubleader)
            else:
                managed_clubs = Club.objects.none()
            
            created_clubs = Club.objects.filter(created_by=user)
            user_clubs = (managed_clubs | created_clubs).distinct()
            
            # Show only approved events from their clubs
            queryset = Event.objects.filter(
                club__in=user_clubs,
                status='approved',
                date_time__gte=timezone.now()
            ).select_related('club', 'approved_by').order_by('date_time')
        else:
            # For students, show events from their clubs + public events (matches calendar)
            student_clubs = Club.objects.filter(
                clubmember__user=user,
                clubmember__status='approved',
                status='approved'
            ).distinct()
            
            queryset = Event.objects.filter(
                Q(club__in=student_clubs) | Q(is_public=True),
                status='approved',
                date_time__gte=timezone.now()
            ).select_related('club', 'approved_by').order_by('date_time')
        
        # Filter by calendar month unless "show all" is requested
        if not show_all:
            from datetime import datetime
            # Filter events to match the calendar month being viewed
            start_of_month = datetime(current_year, current_month, 1)
            if current_month == 12:
                end_of_month = datetime(current_year + 1, 1, 1)
            else:
                end_of_month = datetime(current_year, current_month + 1, 1)
            
            queryset = queryset.filter(
                date_time__gte=start_of_month,
                date_time__lt=end_of_month
            )
        
        # Search functionality for all user types
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(description__icontains=search) |
                Q(location__icontains=search) |
                Q(club__name__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if user.is_activity_center_staff:
            # Admin statistics - all events
            total_approved_events = Event.objects.filter(status='approved').count()
            upcoming_approved_events = Event.objects.filter(
                status='approved',
                date_time__gte=timezone.now()
            ).count()
            
            # Get unique clubs with approved events
            clubs_with_events = Event.objects.filter(
                status='approved'
            ).values('club').distinct().count()
            
            context_title = "All Events Calendar"
            context_subtitle = "Supreme Admin view of all authorized events"
            
        elif user.is_club_leader:
            # Club leader statistics - only their clubs' events
            if hasattr(user, 'clubleader'):
                managed_clubs = Club.objects.filter(leader=user.clubleader)
            else:
                managed_clubs = Club.objects.none()
            
            created_clubs = Club.objects.filter(created_by=user)
            user_clubs = (managed_clubs | created_clubs).distinct()
            
            total_approved_events = Event.objects.filter(
                club__in=user_clubs,
                status='approved'
            ).count()
            upcoming_approved_events = Event.objects.filter(
                club__in=user_clubs,
                status='approved',
                date_time__gte=timezone.now()
            ).count()
            
            clubs_with_events = user_clubs.count()
            
            context_title = "My Clubs' Events"
            context_subtitle = f"Events from your {clubs_with_events} managed club{'s' if clubs_with_events != 1 else ''}"
            
        else:
            # Student statistics - now using unified queryset that matches calendar
            # Get clubs user is an approved member of
            student_clubs = Club.objects.filter(
                clubmember__user=user,
                clubmember__status='approved',
                status='approved'
            ).distinct()
            
            # General stats for display
            total_approved_events = Event.objects.filter(status='approved').count()
            upcoming_approved_events = Event.objects.filter(
                status='approved',
                date_time__gte=timezone.now()
            ).count()
            
            clubs_with_events = Event.objects.filter(
                status='approved'
            ).values('club').distinct().count()
            
            context_title = "Events Calendar"
            context_subtitle = "Discover events from your clubs and explore new opportunities"
            
            # Add student-specific context
            context.update({
                'student_clubs': student_clubs,
                'student_clubs_count': student_clubs.count(),
            })
        
        # Add calendar functionality
        calendar_data = self._generate_calendar_data(user)
        
        # Add filtering information
        from datetime import date
        today = date.today()
        current_month = int(self.request.GET.get('month', today.month))
        current_year = int(self.request.GET.get('year', today.year))
        show_all = self.request.GET.get('show_all', 'false').lower() == 'true'
        
        context.update({
            'search_query': self.request.GET.get('search', ''),
            'total_approved_events': total_approved_events,
            'upcoming_approved_events': upcoming_approved_events,
            'clubs_with_events': clubs_with_events,
            'context_title': context_title,
            'context_subtitle': context_subtitle,
            # Calendar-specific context
            'calendar_data': calendar_data,
            'current_month': calendar_data['current_month'],
            'current_year': calendar_data['current_year'],
            'calendar_weeks': calendar_data['weeks'],
            'month_name': calendar_data['month_name'],
            'events_by_date': calendar_data['events_by_date'],
            'has_calendar_events': calendar_data['has_events'],
            # Event filtering context
            'show_all_events': show_all,
            'filtered_month': current_month,
            'filtered_year': current_year,
            'month_filter_name': calendar_data['month_name'],
        })
        
        return context
    
    def _generate_calendar_data(self, user):
        """Generate calendar grid data with events mapped to dates"""
        import calendar
        from datetime import datetime, date
        
        # Get current month or month from URL parameter
        today = date.today()
        month = int(self.request.GET.get('month', today.month))
        year = int(self.request.GET.get('year', today.year))
        
        # Validate month/year bounds
        if month < 1 or month > 12:
            month = today.month
        if year < 2020 or year > 2030:
            year = today.year
        
        # Get all events for this month based on user permissions
        events_query = self._get_calendar_events(user, year, month)
        
        # Group events by date
        events_by_date = {}
        for event in events_query:
            event_date = event.date_time.date()
            date_key = event_date.day
            
            if date_key not in events_by_date:
                events_by_date[date_key] = []
            events_by_date[date_key].append({
                'id': event.id,
                'title': event.title,
                'time': event.date_time.strftime('%H:%M'),
                'club': event.club.name,
                'location': event.location,
                'is_today': event_date == today,
                'is_past': event_date < today,
                'status': event.status,
            })
        
        # Generate calendar grid
        cal = calendar.Calendar(firstweekday=0)  # Monday first
        month_days = cal.monthdayscalendar(year, month)
        
        # Build weeks with day info
        weeks = []
        for week in month_days:
            week_data = []
            for day in week:
                if day == 0:
                    # Day from previous/next month
                    week_data.append({
                        'day': '',
                        'is_current_month': False,
                        'is_today': False,
                        'events': [],
                        'event_count': 0,
                    })
                else:
                    current_date = date(year, month, day)
                    day_events = events_by_date.get(day, [])
                    
                    week_data.append({
                        'day': day,
                        'is_current_month': True,
                        'is_today': current_date == today,
                        'is_past': current_date < today,
                        'events': day_events,
                        'event_count': len(day_events),
                        'has_events': len(day_events) > 0,
                    })
            weeks.append(week_data)
        
        return {
            'current_month': month,
            'current_year': year,
            'month_name': calendar.month_name[month],
            'weeks': weeks,
            'events_by_date': events_by_date,
            'has_events': len(events_by_date) > 0,
            'weekday_headers': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        }
    
    def _get_calendar_events(self, user, year, month):
        """Get events for calendar based on user permissions"""
        from datetime import datetime
        
        # Date range for the month
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        if user.is_activity_center_staff:
            # Admins see all approved events
            return Event.objects.filter(
                status='approved',
                date_time__gte=start_date,
                date_time__lt=end_date
            ).select_related('club').order_by('date_time')
            
        elif user.is_club_leader:
            # Club leaders see events from their clubs
            if hasattr(user, 'clubleader'):
                managed_clubs = Club.objects.filter(leader=user.clubleader)
            else:
                managed_clubs = Club.objects.none()
            
            created_clubs = Club.objects.filter(created_by=user)
            user_clubs = (managed_clubs | created_clubs).distinct()
            
            return Event.objects.filter(
                club__in=user_clubs,
                status='approved',
                date_time__gte=start_date,
                date_time__lt=end_date
            ).select_related('club').order_by('date_time')
            
        else:
            # Students see events from their clubs + public events from other clubs
            student_clubs = Club.objects.filter(
                clubmember__user=user,
                clubmember__status='approved',
                status='approved'
            ).distinct()
            
            return Event.objects.filter(
                Q(club__in=student_clubs) | Q(is_public=True),
                status='approved',
                date_time__gte=start_date,
                date_time__lt=end_date
            ).select_related('club').order_by('date_time')

class ClubEventsView(LoginRequiredMixin, generic.ListView):
    template_name = "leads/club_events.html"
    context_object_name = "events"
    paginate_by = 20
    
    def get_queryset(self):
        club_pk = self.kwargs['club_pk']
        user = self.request.user
        
        # Check if user has access to this club (for MY CLUBS section)
        has_club_access = False
        if user.is_activity_center_staff:
            # Admins can see all clubs
            self.club = get_object_or_404(Club, pk=club_pk, organization=user.userprofile)
            has_club_access = True
        else:
            # Check if user owns or leads this club
            try:
                if hasattr(user, 'clubleader'):
                    self.club = get_object_or_404(Club, 
                        Q(pk=club_pk) & (Q(created_by=user) | Q(leader=user.clubleader))
                    )
                else:
                    self.club = get_object_or_404(Club, pk=club_pk, created_by=user)
                has_club_access = True
            except:
                # If not owner/leader, check if it's a public approved club
                self.club = get_object_or_404(Club, pk=club_pk, status='approved')
                has_club_access = False
        
        # Filter events based on access level
        if has_club_access:
            # Show all events for club owners/leaders/admins (including cancelled)
            queryset = Event.objects.filter(club=self.club)
        else:
            # Show only public approved events for regular users (exclude cancelled)
            queryset = Event.objects.filter(
                club=self.club,
                status='approved',
                is_public=True
            )
        
        # Optional search within club events
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(description__icontains=search) |
                Q(location__icontains=search)
            )
        
        return queryset.order_by('-date_time')  # Show newest first
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['club'] = self.club
        context['search_query'] = self.request.GET.get('search', '')
        
        # Check if user has management access
        user = self.request.user
        has_club_access = False
        if user.is_activity_center_staff:
            has_club_access = True
        elif hasattr(user, 'clubleader') and self.club.leader == user.clubleader:
            has_club_access = True
        elif self.club.created_by == user:
            has_club_access = True
        
        context['has_club_access'] = has_club_access
        
        # Separate events by status and time
        now = timezone.now()
        all_events = self.get_queryset()
        
        # Separate cancelled events for special display
        cancelled_events = all_events.filter(status='cancelled')
        active_events = all_events.exclude(status='cancelled')
        
        context['upcoming_events'] = active_events.filter(date_time__gte=now).order_by('date_time')
        context['past_events'] = active_events.filter(date_time__lt=now).order_by('-date_time')
        context['cancelled_events'] = cancelled_events.order_by('-date_time')
        
        # Add counts for statistics
        context['upcoming_count'] = context['upcoming_events'].count()
        context['past_count'] = context['past_events'].count()
        context['cancelled_count'] = context['cancelled_events'].count()
        
        return context

class EventDetailView(LoginRequiredMixin, generic.DetailView):
    template_name = "leads/event_detail.html"
    context_object_name = "event"
    
    def get_queryset(self):
        """Show approved events, with special access for staff and event creators"""
        user = self.request.user
        
        # Base queryset for approved events (public access)
        queryset = Event.objects.filter(status='approved')
        
        # Extended access for staff and event creators
        if user.is_activity_center_staff or user.is_supreme_admin:
            # Staff can see all events regardless of status
            queryset = Event.objects.all()
        elif hasattr(user, 'clubleader'):
            # Club leaders can see their own events regardless of status
            queryset = Event.objects.filter(
                models.Q(status='approved') | 
                models.Q(created_by=user)
            )
        
        return queryset.select_related('club', 'approved_by', 'created_by')
    
    def get_object(self, queryset=None):
        """Override to provide better error messages"""
        if queryset is None:
            queryset = self.get_queryset()
        
        pk = self.kwargs.get('pk')
        
        try:
            # Try to get the object from allowed queryset
            obj = queryset.get(pk=pk)
            return obj
        except Event.DoesNotExist:
            # Check if event exists but user doesn't have access
            try:
                restricted_event = Event.objects.get(pk=pk)
                # Event exists but user doesn't have permission
                raise PermissionError(f"Event '{restricted_event.title}' exists but is not accessible. Status: {restricted_event.get_status_display()}")
            except Event.DoesNotExist:
                # Event truly doesn't exist
                raise Http404(f"No event found with ID {pk}. The event may have been deleted or never existed.")
    
    def dispatch(self, request, *args, **kwargs):
        """Handle permission errors gracefully"""
        try:
            return super().dispatch(request, *args, **kwargs)
        except PermissionError as e:
            messages.error(request, str(e))
            return redirect('leads:event_calendar')
        except Http404 as e:
            messages.error(request, str(e))
            return redirect('leads:event_calendar')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event = self.get_object()
        user = self.request.user
        
        # Check registration status for authenticated users
        is_registered = False
        registration = None
        can_register = False
        is_club_member = False
        has_pending_membership_request = False
        can_request_membership = False
        
        if user.is_authenticated and not (user.is_activity_center_staff or user.is_supreme_admin):
            # Check if user is registered for this event
            try:
                registration = EventRegistration.objects.get(user=user, event=event)
                is_registered = True
            except EventRegistration.DoesNotExist:
                pass
            
            # Check if user is a member of the club hosting this event
            try:
                club_membership = ClubMember.objects.get(user=user, club=event.club)
                is_club_member = club_membership.status == 'approved'
            except ClubMember.DoesNotExist:
                is_club_member = False
            
            # Check if user has a pending membership request for this club
            try:
                membership_request = MembershipRequest.objects.get(user=user, club=event.club)
                has_pending_membership_request = membership_request.status == 'pending'
            except MembershipRequest.DoesNotExist:
                has_pending_membership_request = False
            
            # User can request membership if they're not a member and don't have a pending request
            can_request_membership = not is_club_member and not has_pending_membership_request
            
            # Can register for event ONLY if:
            # 1. User is a member of the club hosting the event
            # 2. Event is open for registration
            # 3. User is not already registered
            # 4. Event hasn't passed
            # 5. Event is not full
            can_register = (
                is_club_member and  # Must be a club member
                event.is_registration_open and 
                not is_registered and
                event.date_time > timezone.now() and
                not event.is_full
            )
        
        # Check if user can provide feedback
        can_feedback = (
            user.is_authenticated and
            is_registered and 
            event.date_time < timezone.now() and
            not EventFeedback.objects.filter(user=user, event=event).exists()
        )
        
        # Context for event details
        context.update({
            'is_registered': is_registered,
            'registration': registration,
            'can_register': can_register,
            'can_feedback': can_feedback,
            'registration_count': event.registration_count,
            'is_full': event.is_full,
            'progress_percentage': round((event.registration_count / event.capacity * 100) if event.capacity > 0 else 0),
            'approved_by_supreme_admin': event.approved_by,
            'approval_date': event.approved_date,
            # Membership checking context
            'is_club_member': is_club_member,
            'has_pending_membership_request': has_pending_membership_request,
            'can_request_membership': can_request_membership,
            # Admin/debugging context
            'event_status': event.status,
            'can_view_all_statuses': user.is_activity_center_staff or user.is_supreme_admin,
        })
        return context

# Membership Request Views
class RequestMembershipView(LoginRequiredMixin, generic.CreateView):
    template_name = "leads/request_membership.html"
    form_class = MembershipRequestForm
    
    def dispatch(self, request, *args, **kwargs):
        # Ensure only non-organizers (students) can request membership
        if request.user.is_authenticated and request.user.is_activity_center_staff:
            messages.error(request, "Administrators cannot request club membership.")
            return redirect('leads:club_directory')
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club_pk = self.kwargs.get('club_pk')
        
        try:
            # Get club regardless of status for better error handling
            club = Club.objects.get(pk=club_pk)
            context['club'] = club
            
            # Check if club is approved
            if club.status != 'approved':
                context['club_not_approved'] = True
                
            # Check existing membership status
            user = self.request.user
            context['existing_membership'] = None
            context['existing_request'] = None
            
            # Check if user is already a member
            try:
                existing_member = ClubMember.objects.get(user=user, club=club)
                context['existing_membership'] = existing_member
            except ClubMember.DoesNotExist:
                pass
            
            # Check if user has pending/existing request
            try:
                existing_request = MembershipRequest.objects.get(user=user, club=club)
                context['existing_request'] = existing_request
            except MembershipRequest.DoesNotExist:
                pass
                
        except Club.DoesNotExist:
            context['club'] = None
            context['club_not_found'] = True
            
        return context
    
    def get(self, request, *args, **kwargs):
        """Override GET to handle various edge cases"""
        club_pk = self.kwargs.get('club_pk')
        
        try:
            club = Club.objects.get(pk=club_pk)
        except Club.DoesNotExist:
            messages.error(request, f"Club not found.")
            return redirect('leads:club_directory')
        
        # Check if club is approved
        if club.status != 'approved':
            messages.error(request, f"Cannot request membership for {club.name}. Club is currently {club.status}.")
            return redirect('leads:club_directory')
        
        # Check if user is already a member
        try:
            existing_member = ClubMember.objects.get(user=request.user, club=club)
            if existing_member.status == 'approved':
                messages.info(request, f"You are already a member of {club.name}.")
                return redirect('leads:club_detail', pk=club.pk)
        except ClubMember.DoesNotExist:
            pass
        
        # Check if user already has ANY request (pending or rejected)
        try:
            existing_request = MembershipRequest.objects.get(user=request.user, club=club)
            if existing_request.status == 'pending':
                messages.warning(request, f"You have already submitted a membership request for {club.name}. Please wait for the club leadership to review your application.")
                return redirect('leads:club_detail', pk=club.pk)
            elif existing_request.status == 'rejected':
                messages.info(request, f"Your previous membership request for {club.name} was rejected. You may submit a new request if you wish.")
                # Allow them to proceed and create a new request
        except MembershipRequest.DoesNotExist:
            pass
        
        return super().get(request, *args, **kwargs)
    
    def form_valid(self, form):
        club_pk = self.kwargs.get('club_pk')
        
        try:
            club = Club.objects.get(pk=club_pk, status='approved')
        except Club.DoesNotExist:
            messages.error(self.request, "Club not found or not available for membership.")
            return redirect('leads:club_directory')
        
        user = self.request.user
        
        # Double-check for existing membership
        if ClubMember.objects.filter(user=user, club=club, status='approved').exists():
            messages.error(self.request, f"You are already a member of {club.name}.")
            return redirect('leads:club_detail', pk=club.pk)
        
        # Prevent duplicate submissions - check for ANY existing request
        try:
            existing_request = MembershipRequest.objects.get(user=user, club=club)
            
            if existing_request.status == 'pending':
                messages.warning(self.request, f"You have already submitted a membership request for {club.name}. Please wait for the club leadership to review your application.")
                return redirect('leads:club_detail', pk=club.pk)
            elif existing_request.status == 'approved':
                # This shouldn't happen, but handle it gracefully
                messages.info(self.request, f"Your membership request for {club.name} was already approved.")
                return redirect('leads:club_detail', pk=club.pk)
            elif existing_request.status == 'rejected':
                # Update the existing rejected request instead of creating new one
                existing_request.status = 'pending'
                existing_request.message = form.cleaned_data.get('message', '')
                existing_request.request_date = timezone.now()
                existing_request.processed_date = None
                existing_request.processed_by = None
                existing_request.save()
                
                messages.success(
                    self.request, 
                    f"Your new membership request for {club.name} has been submitted successfully!"
                )
                
                # Send confirmation email to user
                self._send_user_confirmation_email(user, club, existing_request)
                
                return redirect('leads:club_detail', pk=club.pk)
                
        except MembershipRequest.DoesNotExist:
            # No existing request, create new one
            pass
        
        # Create new membership request
        membership_request = form.save(commit=False)
        membership_request.user = user
        membership_request.club = club
        membership_request.status = 'pending'
        membership_request.request_date = timezone.now()
        
        try:
            membership_request.save()
            
            messages.success(
                self.request, 
                f"Membership request submitted successfully! Your request to join {club.name} is now under review."
            )
            
            # Send confirmation email to user
            self._send_user_confirmation_email(user, club, membership_request)
            
            # Send notification email to club leaders (non-blocking)
            self._send_leader_notification_email(user, club, membership_request)
                
        except Exception as e:
            messages.error(self.request, f"An error occurred while submitting your request. Please try again.")
            return self.form_invalid(form)
        
        return redirect('leads:club_detail', pk=club.pk)
    
    def _send_user_confirmation_email(self, user, club, membership_request):
        """Send confirmation email to the user who submitted the request"""
        try:
            send_mail(
                subject=f"✅ Membership Request Confirmation - {club.name}",
                message=f"""
Dear {user.get_full_name() or user.username},

Thank you for your interest in joining {club.name}!

Your membership request has been successfully submitted and received. Here are the details:

📋 Request Details:
• Club: {club.name}
• Submitted: {membership_request.request_date.strftime('%B %d, %Y at %I:%M %p')}
• Status: Pending Review
• Request ID: #{membership_request.id}

💬 Your Message:
{membership_request.message or 'No message provided'}

🔄 What happens next?
• Club leadership will review your request
• You'll receive an email notification with their decision
• If approved, you'll gain access to club events and activities
• If you have questions, you can contact the club at {club.contact_email}

📧 Club Contact: {club.contact_email}
{f'📞 Club Phone: {club.contact_phone}' if club.contact_phone else ''}

Thank you for your patience during the review process!

Best regards,
{club.name} & Club Management System
                """.strip(),
                from_email="clubs@university.edu",
                recipient_list=[user.email],
                fail_silently=True
            )
        except Exception:
            pass  # Don't break the process if email fails
    
    def _send_leader_notification_email(self, user, club, membership_request):
        """Send notification email to club leaders"""
        try:
            club_leaders = ClubLeader.objects.filter(club=club)
            if club_leaders.exists():
                leader_emails = [leader.user.email for leader in club_leaders if leader.user.email]
                if leader_emails:
                    send_mail(
                        subject=f"🔔 New Membership Request - {club.name}",
                        message=f"""
A new membership request has been submitted for {club.name}.

👤 Student Information:
• Name: {user.get_full_name() or user.username}
• Email: {user.email}
• Username: {user.username}

📋 Request Details:
• Submitted: {membership_request.request_date.strftime('%B %d, %Y at %I:%M %p')}
• Request ID: #{membership_request.id}

💬 Message from student:
{membership_request.message or 'No message provided'}

🎯 Action Required:
Please review this request in the admin panel and approve or reject it.

📊 Club Statistics:
• Current Members: {club.member_count}
• Pending Requests: {club.pending_membership_requests_count}

Best regards,
Club Management System
                        """.strip(),
                        from_email="clubs@university.edu",
                        recipient_list=leader_emails,
                        fail_silently=True
                    )
        except Exception:
            pass  # Don't break the process if email fails

class EventRegistrationView(LoginRequiredMixin, generic.CreateView):
    template_name = "leads/event_registration.html"
    form_class = EventRegistrationForm
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['event'] = get_object_or_404(Event, pk=self.kwargs['event_pk'], status='approved')
        return context
    
    def form_valid(self, form):
        event = get_object_or_404(Event, pk=self.kwargs['event_pk'], status='approved')
        user = self.request.user
        
        # Check if user is a member of the club hosting this event
        try:
            club_membership = ClubMember.objects.get(user=user, club=event.club)
            if club_membership.status != 'approved':
                messages.error(self.request, f"You must be an approved member of {event.club.name} to register for their events.")
                return redirect('leads:event_detail', pk=event.pk)
        except ClubMember.DoesNotExist:
            messages.error(self.request, f"You must be a member of {event.club.name} to register for their events. Please join the club first.")
            return redirect('leads:event_detail', pk=event.pk)
        
        # Check if already registered
        if EventRegistration.objects.filter(user=user, event=event).exists():
            messages.error(self.request, "You are already registered for this event.")
            return redirect('leads:event_detail', pk=event.pk)
        
        # Check if event is full
        if event.is_full:
            messages.error(self.request, "This event is full.")
            return redirect('leads:event_detail', pk=event.pk)
        
        # Check if registration is still open
        if not event.is_registration_open:
            messages.error(self.request, "Registration for this event is closed.")
            return redirect('leads:event_detail', pk=event.pk)
        
        registration = form.save(commit=False)
        registration.user = user
        registration.event = event
        registration.save()
        
        # Send confirmation email
        send_mail(
            subject=f"Event Registration Confirmation - {event.title}",
            message=f"You have successfully registered for {event.title} on {event.date_time}.",
            from_email="events@clubmgmt.com",
            recipient_list=[user.email]
        )
        
        messages.success(self.request, "You have successfully registered for this event!")
        return redirect('leads:event_detail', pk=event.pk)

class EventFeedbackView(LoginRequiredMixin, generic.CreateView):
    template_name = "leads/event_feedback.html"
    form_class = EventFeedbackForm
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['event'] = get_object_or_404(Event, pk=self.kwargs['event_pk'])
        return context
    
    def form_valid(self, form):
        event = get_object_or_404(Event, pk=self.kwargs['event_pk'])
        
        # Check if user attended the event
        if not EventRegistration.objects.filter(
            user=self.request.user, 
            event=event, 
            attended=True
        ).exists():
            messages.error(self.request, "You can only provide feedback for events you attended.")
            return redirect('leads:event_detail', pk=event.pk)
        
        # Check if feedback already exists
        if EventFeedback.objects.filter(user=self.request.user, event=event).exists():
            messages.error(self.request, "You have already provided feedback for this event.")
            return redirect('leads:event_detail', pk=event.pk)
        
        feedback = form.save(commit=False)
        feedback.user = self.request.user
        feedback.event = event
        feedback.save()
        
        messages.success(self.request, "Thank you for your feedback!")
        return redirect('leads:event_detail', pk=event.pk)

# Event Management Views (For Club Leaders)
class ClubEventListView(ClubManagerAndLoginRequiredMixin, generic.ListView):
    template_name = "leads/club_event_list.html"
    context_object_name = "events"
    
    def get_queryset(self):
        user = self.request.user
        
        if user.is_activity_center_staff:
            # Admins can see all events
            return Event.objects.filter(club__organization=user.userprofile).order_by('-created_date')
        else:
            # For club leaders/owners, show events from all their clubs
            if hasattr(user, 'clubleader'):
                clubs = Club.objects.filter(
                    Q(created_by=user) | Q(leader=user.clubleader)
                )
            else:
                clubs = Club.objects.filter(created_by=user)
            
            return Event.objects.filter(club__in=clubs).order_by('-created_date')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get user's clubs for context
        if user.is_activity_center_staff:
            user_clubs = Club.objects.filter(organization=user.userprofile)
        else:
            if hasattr(user, 'clubleader'):
                user_clubs = Club.objects.filter(
                    Q(created_by=user) | Q(leader=user.clubleader)
                )
            else:
                user_clubs = Club.objects.filter(created_by=user)
        
        context['user_clubs'] = user_clubs
        
        # Add event counts by status
        events = self.get_queryset()
        context.update({
            'total_events': events.count(),
            'pending_count': events.filter(status='pending').count(),
            'approved_count': events.filter(status='approved').count(),
            'draft_count': events.filter(status='draft').count(),
        })
        
        return context

class ClubEventCreateView(ClubManagerAndLoginRequiredMixin, generic.CreateView):
    template_name = "leads/club_event_create.html"
    form_class = EventCreationForm
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club_pk = self.kwargs['club_pk']
        
        # Get the specific club and verify user has permission
        user = self.request.user
        if user.is_activity_center_staff:
            club = get_object_or_404(Club, pk=club_pk, organization=user.userprofile)
        else:
            # For non-admins, ensure they own or lead this specific club
            if hasattr(user, 'clubleader'):
                club = get_object_or_404(Club, 
                    Q(pk=club_pk) & (Q(created_by=user) | Q(leader=user.clubleader))
                )
            else:
                club = get_object_or_404(Club, pk=club_pk, created_by=user)
        
        context['club'] = club
        return context
    
    def form_valid(self, form):
        from django.db import transaction
        
        club_pk = self.kwargs['club_pk']
        
        # Get the specific club and verify user has permission
        user = self.request.user
        if user.is_activity_center_staff:
            club = get_object_or_404(Club, pk=club_pk, organization=user.userprofile)
        else:
            # For non-admins, ensure they own or lead this specific club
            if hasattr(user, 'clubleader'):
                club = get_object_or_404(Club, 
                    Q(pk=club_pk) & (Q(created_by=user) | Q(leader=user.clubleader))
                )
            else:
                club = get_object_or_404(Club, pk=club_pk, created_by=user)
        
        # Extract form data for duplicate checking
        title = form.cleaned_data.get('title', '').strip()
        date_time = form.cleaned_data.get('date_time')
        location = form.cleaned_data.get('location', '').strip()
        club = form.cleaned_data.get('club')
        
        # Check for potential duplicates within a 1-hour window
        if date_time and club:
            time_window_start = date_time - timedelta(hours=1)
            time_window_end = date_time + timedelta(hours=1)
            
            # Check for existing events with same title, club, and similar time
            existing_events = Event.objects.filter(
                club=club,
                title__iexact=title,
                date_time__range=(time_window_start, time_window_end)
            ).exclude(status='cancelled')
            
            if existing_events.exists():
                existing_event = existing_events.first()
                messages.error(
                    self.request, 
                    f"⚠️ Duplicate Event Detected: An event with the title '{title}' "
                    f"is already scheduled for {club.name} around the same time "
                    f"({existing_event.date_time.strftime('%B %d, %Y at %I:%M %p')}). "
                    f"Please check existing events or modify the title/time if this is a different event."
                )
                return self.form_invalid(form)
            
            # Additional check for same location and time (different title)
            location_conflicts = Event.objects.filter(
                club=club,
                location__iexact=location,
                date_time__range=(time_window_start, time_window_end)
            ).exclude(status='cancelled')
            
            if location_conflicts.exists() and location:
                conflicting_event = location_conflicts.first()
                messages.warning(
                    self.request,
                    f"⚠️ Location Conflict Warning: Another event '{conflicting_event.title}' "
                    f"is scheduled at the same location '{location}' around the same time. "
                    f"Please verify this is intentional or choose a different location/time."
                )
                # Don't block this, just warn
        
        # Use database transaction to prevent race conditions
        try:
            with transaction.atomic():
                # Set the event creator and status
                form.instance.created_by = self.request.user
                form.instance.status = 'pending'  # Requires Supreme Admin approval
                
                # Create the event
                response = super().form_valid(form)
                
                # Send notification to Supreme Admin
                # TODO: Implement email notification to Supreme Admin
                
                messages.success(
                    self.request, 
                    f'✅ Event creation request for "{form.instance.title}" has been submitted successfully! '
                    'It will be reviewed by the Supreme Administrator and you will be notified of the decision.'
                )
                
                # Log the event creation for audit trail
                import logging
                logger = logging.getLogger(__name__)
                logger.info(
                    f"Event request created: '{form.instance.title}' by {self.request.user.username} "
                    f"for club '{form.instance.club.name}' (ID: {form.instance.id})"
                )
                
                return response
                
        except Exception as e:
            messages.error(
                self.request, 
                f"❌ An error occurred while submitting your event request. Please try again. "
                f"If the problem persists, contact the system administrator."
            )
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Event request creation failed: {str(e)} - User: {self.request.user.username}")
            return self.form_invalid(form)

class ClubEventUpdateView(ClubManagerAndLoginRequiredMixin, generic.UpdateView):
    template_name = "leads/club_event_update.html"
    form_class = EventCreationForm
    context_object_name = "event"
    
    def get_queryset(self):
        # Try to get club through clubleader relationship first
        try:
            club = get_object_or_404(Club, clubleader__user=self.request.user)
        except:
            # Fallback: get club created by this user
            club = get_object_or_404(Club, created_by=self.request.user)
        return Event.objects.filter(club=club)
    
    def get_success_url(self):
        # Get the club for this event and redirect to its events page
        event = self.get_object()
        return reverse("leads:club_events", kwargs={'club_pk': event.club.pk})

# Admin Views (For Activity Center Staff)
class AdminDashboardView(OrganizorAndLoginRequiredMixin, generic.TemplateView):
    template_name = "leads/admin_dashboard.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add any additional context data for the admin dashboard
        user = self.request.user
        
        # Get basic statistics
        total_clubs = Club.objects.count()
        total_events = Event.objects.count()
        total_members = ClubMember.objects.count()
        
        context.update({
            'total_clubs': total_clubs,
            'total_events': total_events,
            'total_members': total_members,
        })
        
        return context

class SupremeAdminLandingView(SupremeAdminRequiredMixin, generic.TemplateView):
    """Beautiful landing page for Supreme Admins with command center interface"""
    template_name = "leads/supreme_admin_landing.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get comprehensive statistics for the command center
        total_clubs = Club.objects.count()
        pending_clubs = Club.objects.filter(status='pending').count()
        approved_clubs = Club.objects.filter(status='approved').count()
        
        total_events = Event.objects.count()
        pending_events = Event.objects.filter(status='pending').count()
        approved_events = Event.objects.filter(status='approved').count()
        
        total_membership_requests = MembershipRequest.objects.count()
        pending_membership_requests = MembershipRequest.objects.filter(status='pending').count()
        
        total_users = User.objects.count()
        total_staff = User.objects.filter(is_activity_center_staff=True).count()
        total_leaders = User.objects.filter(is_club_leader=True).count()
        total_members = ClubMember.objects.filter(status='approved').count()
        
        # Recent activity for dashboard preview
        recent_clubs = Club.objects.filter(status='pending').order_by('-created_date')[:3]
        recent_events = Event.objects.filter(status='pending').order_by('-created_date')[:3]
        recent_membership_requests = MembershipRequest.objects.filter(status='pending').order_by('-request_date')[:3]
        
        context.update({
            # Club statistics
            'total_clubs': total_clubs,
            'pending_clubs': pending_clubs,
            'approved_clubs': approved_clubs,
            
            # Event statistics
            'total_events': total_events,
            'pending_events': pending_events,
            'approved_events': approved_events,
            
            # Membership statistics
            'total_membership_requests': total_membership_requests,
            'pending_membership_requests': pending_membership_requests,
            
            # User statistics
            'total_users': total_users,
            'total_staff': total_staff,
            'total_leaders': total_leaders,
            'total_members': total_members,
            
            # Recent activity
            'recent_clubs': recent_clubs,
            'recent_events': recent_events,
            'recent_membership_requests': recent_membership_requests,
            
            # System status
            'system_status': 'online',
            'database_status': 'active',
            'security_status': 'enabled',
        })
        
        return context

class ClubApprovalListView(SupremeAdminRequiredMixin, generic.ListView):
    template_name = "leads/club_approval_list.html"
    context_object_name = "clubs"
    paginate_by = 12
    
    def get_queryset(self):
        status_filter = self.request.GET.get('status', 'all')
        search_query = self.request.GET.get('search', '')
        
        queryset = Club.objects.all().select_related('created_by', 'approved_by', 'leader__user').order_by('-created_date')
        
        # Filter by status
        if status_filter and status_filter != 'all':
            queryset = queryset.filter(status=status_filter)
        
        # Search functionality
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(created_by__username__icontains=search_query) |
                Q(created_by__first_name__icontains=search_query) |
                Q(created_by__last_name__icontains=search_query)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get real-time statistics
        all_clubs = Club.objects.all()
        pending_clubs = all_clubs.filter(status='pending')
        approved_clubs = all_clubs.filter(status='approved')
        rejected_clubs = all_clubs.filter(status='rejected')
        
        # Calculate time-based statistics
        from datetime import datetime, timedelta
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        # Recent activity statistics
        recent_submissions = all_clubs.filter(created_date__date__gte=week_ago).count()
        recent_approvals = approved_clubs.filter(approved_date__date__gte=week_ago).count()
        recent_rejections = rejected_clubs.filter(approved_date__date__gte=week_ago).count()
        
        # Priority clubs (pending for more than 7 days)
        priority_clubs = pending_clubs.filter(created_date__date__lte=week_ago)
        
        context.update({
            # Status counts
            'total_clubs': all_clubs.count(),
            'pending_count': pending_clubs.count(),
            'approved_count': approved_clubs.count(),
            'rejected_count': rejected_clubs.count(),
            
            # Recent activity
            'recent_submissions': recent_submissions,
            'recent_approvals': recent_approvals,
            'recent_rejections': recent_rejections,
            
            # Priority items
            'priority_clubs': priority_clubs,
            'priority_count': priority_clubs.count(),
            
            # Current filters
            'current_status': self.request.GET.get('status', 'all'),
            'search_query': self.request.GET.get('search', ''),
            
            # Average processing time
            'avg_processing_days': self._calculate_avg_processing_time(),
        })
        
        return context
    
    def _calculate_avg_processing_time(self):
        """Calculate average processing time for approved/rejected clubs"""
        processed_clubs = Club.objects.filter(
            status__in=['approved', 'rejected'],
            approved_date__isnull=False
        ).exclude(created_date__isnull=True)
        
        if not processed_clubs.exists():
            return 0
        
        total_days = 0
        count = 0
        
        for club in processed_clubs:
            if club.approved_date and club.created_date:
                delta = club.approved_date.date() - club.created_date.date()
                total_days += delta.days
                count += 1
        
        return round(total_days / count, 1) if count > 0 else 0

class ClubApprovalView(SupremeAdminRequiredMixin, generic.UpdateView):
    template_name = "leads/club_approval.html"
    form_class = ClubApprovalForm
    context_object_name = "club"
    
    def get_queryset(self):
        # Supreme Admin can approve clubs from any organization
        return Club.objects.filter(status='pending')
    
    def form_valid(self, form):
        club = form.save(commit=False)
        if club.status == 'approved':
            club.approved_date = timezone.now()
            club.approved_by = self.request.user
        club.save()
        
        # Send notification email
        if club.created_by and club.created_by.email:
            send_mail(
                subject=f"Club Registration {club.status.title()}",
                message=f"Your club '{club.name}' has been {club.status}.",
                from_email="admin@clubmgmt.com",
                recipient_list=[club.created_by.email],
                fail_silently=True
            )
        
        messages.success(self.request, f"Club has been {club.status}!")
        return redirect('leads:club_approval_list')

class EventApprovalListView(SupremeAdminRequiredMixin, generic.ListView):
    template_name = "leads/event_approval_list.html"
    context_object_name = "events"
    
    def get_queryset(self):
        return Event.objects.filter(status='pending').order_by('-created_date')

class EventApprovalView(SupremeAdminRequiredMixin, generic.DetailView):
    template_name = "leads/event_approval.html"
    context_object_name = "event"
    
    def get_queryset(self):
        return Event.objects.filter(status='pending')
    
    def post(self, request, pk):
        event = get_object_or_404(Event, pk=pk, status='pending')
        status = request.POST.get('status')
        rejection_reason = request.POST.get('rejection_reason', '')
        admin_notes = request.POST.get('admin_notes', '')
        
        if status not in ['approved', 'rejected']:
            messages.error(request, "Invalid authorization decision.")
            return redirect('leads:event_approval', pk=pk)
        
        # Update event status
        event.status = status
        event.approved_by = request.user
        event.approved_date = timezone.now()
        
        if status == 'rejected' and rejection_reason:
            event.rejection_reason = rejection_reason
            
        if admin_notes:
            event.admin_notes = admin_notes
            
        event.save()
        
        # Send comprehensive notification email
        if status == 'approved':
            email_subject = f"🎉 Event Authorization Approved - {event.title}"
            email_message = f"""Dear {event.created_by.get_full_name() or event.created_by.username},

Congratulations! Your event authorization request has been approved by the Activity Center Administration.

EVENT DETAILS:
📅 Event: {event.title}
🏢 Club: {event.club.name}
📍 Location: {event.location}
🗓️ Date & Time: {event.date_time.strftime('%A, %B %d, %Y at %I:%M %p')}
👥 Capacity: {event.capacity} people

Your event is now authorized and will be visible to students for registration. You can proceed with your event planning and promotion activities.

NEXT STEPS:
• Monitor event registrations through your club dashboard
• Prepare any necessary materials or resources
• Send reminders to registered participants closer to the event date
• Submit post-event reports as required

If you have any questions about your authorized event, please contact the Activity Center Administration.

Best regards,
Activity Center Administration
Supreme Admin Authority"""
            
            messages.success(request, f"✅ Event '{event.title}' has been authorized! Club leader has been notified.")
            
        else:
            email_subject = f"❌ Event Authorization Rejected - {event.title}"
            email_message = f"""Dear {event.created_by.get_full_name() or event.created_by.username},

We regret to inform you that your event authorization request has been rejected by the Activity Center Administration.

EVENT DETAILS:
📅 Event: {event.title}
🏢 Club: {event.club.name}
📍 Location: {event.location}
🗓️ Date & Time: {event.date_time.strftime('%A, %B %d, %Y at %I:%M %p')}

REJECTION REASON:
{rejection_reason if rejection_reason else 'No specific reason provided.'}

WHAT YOU CAN DO:
• Review the rejection reason carefully
• Make necessary adjustments to your event proposal
• Resubmit your event request with the required modifications
• Contact the Activity Center Administration if you need clarification

We encourage you to address the concerns raised and resubmit your event proposal. The Activity Center Administration is committed to supporting quality events that benefit the student community.

If you have any questions about this decision, please contact the Activity Center Administration.

Best regards,
Activity Center Administration
Supreme Admin Authority"""
            
            messages.warning(request, f"❌ Event '{event.title}' authorization has been rejected. Club leader has been notified with detailed feedback.")
        
        # Send email notification
        try:
            send_mail(
                subject=email_subject,
                message=email_message,
                from_email="admin@clubmgmt.com",
                recipient_list=[event.created_by.email],
                fail_silently=False
            )
        except Exception as e:
            messages.warning(request, f"Authorization processed successfully, but email notification failed: {str(e)}")
        
        return redirect('leads:event_approval_list')

class ClubApproveView(SupremeAdminRequiredMixin, generic.DetailView):
    template_name = "leads/club_approve_confirm.html"
    context_object_name = "club"
    
    def get_queryset(self):
        # Supreme Admin can approve clubs from any organization
        return Club.objects.filter(status='pending')
    
    def post(self, request, pk):
        try:
            club = get_object_or_404(Club, pk=pk, status='pending')
            club.status = 'approved'
            club.approved_by = request.user
            club.approved_date = timezone.now()
            club.save()
            
            messages.success(request, f"Club '{club.name}' has been approved!")
            
            # Send notification email to club creator
            if club.created_by and club.created_by.email:
                send_mail(
                    subject=f"Club Application Approved: {club.name}",
                    message=f"Congratulations! Your club '{club.name}' has been approved and is now active.",
                    from_email="clubs@university.edu",
                    recipient_list=[club.created_by.email],
                    fail_silently=True
                )
            
            return redirect('leads:club_approval_list')
            
        except Club.DoesNotExist:
            messages.error(request, f"Club with ID {pk} not found or is not pending approval.")
            return redirect('leads:club_approval_list')

class ClubRejectView(SupremeAdminRequiredMixin, generic.DetailView):
    template_name = "leads/club_reject_confirm.html"
    context_object_name = "club"
    
    def get_queryset(self):
        # Supreme Admin can reject clubs from any organization
        return Club.objects.filter(status='pending')
    
    def post(self, request, pk):
        try:
            club = get_object_or_404(Club, pk=pk, status='pending')
            rejection_reason = request.POST.get('rejection_reason', 'No reason provided')
            
            club.status = 'rejected'
            club.rejection_reason = rejection_reason
            club.approved_by = request.user
            club.approved_date = timezone.now()
            club.save()
            
            messages.warning(request, f"Club '{club.name}' has been rejected.")
            
            # Send notification email to club creator
            if club.created_by and club.created_by.email:
                send_mail(
                    subject=f"Club Application Rejected: {club.name}",
                    message=f"Unfortunately, your club application for '{club.name}' has been rejected.\n\nReason: {rejection_reason}",
                    from_email="clubs@university.edu",
                    recipient_list=[club.created_by.email],
                    fail_silently=True
                )
            
            return redirect('leads:club_approval_list')
            
        except Club.DoesNotExist:
            messages.error(request, f"Club with ID {pk} not found or is not pending approval.")
            return redirect('leads:club_approval_list')

class AssignLeaderToClubView(OrganizorAndLoginRequiredMixin, generic.FormView):
    template_name = "leads/assign_leader_to_club.html"
    form_class = AssignLeaderToClubForm
    
    def get_form_kwargs(self, **kwargs):
        kwargs = super(AssignLeaderToClubView, self).get_form_kwargs(**kwargs)
        kwargs.update({
            "request": self.request
        })
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club = get_object_or_404(Club, pk=self.kwargs['pk'], organization=self.request.user.userprofile)
        context['club'] = club
        return context
    
    def get_success_url(self):
        return reverse("leads:lead_list")
    
    def form_valid(self, form):
        leader = form.cleaned_data["leader"]
        club = get_object_or_404(Club, pk=self.kwargs['pk'], organization=self.request.user.userprofile)
        
        # Assign the leader to the club
        club.leader = leader
        club.save()
        
        messages.success(self.request, f"Leader {leader.user.get_full_name() or leader.user.username} has been assigned to {club.name}!")
        return super(AssignLeaderToClubView, self).form_valid(form)

class StudentSignupView(generic.CreateView):
    template_name = 'registration/student_signup.html'
    form_class = StudentSignupForm
    
    def get_success_url(self):
        return reverse("login")
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Account created successfully! You can now log in and start exploring clubs.")
        return response

class StudentDashboardView(LoginRequiredMixin, generic.TemplateView):
    template_name = "leads/student_dashboard.html"
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow students (non-organizers) to access this view
        if request.user.is_authenticated and request.user.is_activity_center_staff:
            return redirect('leads:admin_dashboard')  # Redirect admins to their dashboard
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get user's membership requests (all statuses for tracking)
        membership_requests = MembershipRequest.objects.filter(user=user).select_related('club').order_by('-request_date')
        
        # Get user's approved club memberships only
        club_memberships = ClubMember.objects.filter(
            user=user, 
            status='approved'
        ).select_related('club')
        
        # Get clubs user is an approved member of
        user_clubs = [membership.club for membership in club_memberships]
        
        # Get upcoming events from user's approved clubs only
        upcoming_events = Event.objects.filter(
            club__in=user_clubs,
            status='approved',
            date_time__gte=timezone.now()
        ).select_related('club').order_by('date_time')[:5]
        
        # Get user's event registrations (only from approved clubs)
        event_registrations = EventRegistration.objects.filter(
            user=user,
            event__club__in=user_clubs
        ).select_related('event', 'event__club').order_by('-registration_date')[:5]
        
        # Get recent announcements from user's approved clubs only
        recent_announcements = ClubAnnouncement.objects.filter(
            club__in=user_clubs,
            target_audience__in=['all', 'members']
        ).select_related('club').order_by('-created_date')[:5]
        
        # Get statistics
        pending_requests_count = membership_requests.filter(status='pending').count()
        approved_memberships_count = club_memberships.count()
        rejected_requests_count = membership_requests.filter(status='rejected').count()
        
        # Get total available clubs for discovery
        total_available_clubs = Club.objects.filter(status='approved').count()
        
        context.update({
            'membership_requests': membership_requests,
            'club_memberships': club_memberships,
            'upcoming_events': upcoming_events,
            'event_registrations': event_registrations,
            'recent_announcements': recent_announcements,
            'pending_requests_count': pending_requests_count,
            'approved_memberships_count': approved_memberships_count,
            'rejected_requests_count': rejected_requests_count,
            'total_available_clubs': total_available_clubs,
        })
        
        return context

class PublicClubDirectoryView(generic.ListView):
    template_name = "leads/public_club_directory.html"
    context_object_name = "clubs"
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Club.objects.filter(status='approved')
        search_form = ClubSearchForm(self.request.GET)
        
        if search_form.is_valid():
            search = search_form.cleaned_data.get('search')
            if search:
                queryset = queryset.filter(
                    Q(name__icontains=search) | 
                    Q(description__icontains=search) |
                    Q(mission_statement__icontains=search)
                )
        
        return queryset.annotate(
            total_members=Count('clubmember'),
            total_events=Count('event')
        ).order_by('name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = ClubSearchForm(self.request.GET)
        return context

class PublicClubDetailView(generic.DetailView):
    template_name = "leads/public_club_detail.html"
    context_object_name = "club"
    
    def get_queryset(self):
        return Club.objects.filter(status='approved')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club = self.get_object()
        user = self.request.user
        
        # Check if user has pending membership request
        has_pending_request = False
        is_member = False
        
        if user.is_authenticated and not user.is_activity_center_staff:
            # Check for pending membership requests
            has_pending_request = MembershipRequest.objects.filter(
                user=user, club=club, status='pending'
            ).exists()
            
            # Check for approved club membership
            is_member = ClubMember.objects.filter(
                user=user, club=club, status='approved'
            ).exists()
        
        # Get upcoming events based on authentication status
        if user.is_authenticated:
            # Authenticated users see more events (up to 8)
            upcoming_events = Event.objects.filter(
                club=club, 
                status='approved',
                is_public=True,
                date_time__gte=timezone.now()
            ).order_by('date_time')[:8]
            
            # Show total count for "View All Events" link
            total_events_count = Event.objects.filter(
                club=club, 
                status='approved',
                is_public=True
            ).count()
        else:
            # Non-authenticated users see limited preview (only 3 events)
            upcoming_events = Event.objects.filter(
                club=club, 
                status='approved',
                is_public=True,
                date_time__gte=timezone.now()
            ).order_by('date_time')[:3]
            
            # Show total count to encourage login
            total_events_count = Event.objects.filter(
                club=club, 
                status='approved',
                is_public=True
            ).count()
        
        # Get recent announcements (public ones)
        announcements = ClubAnnouncement.objects.filter(
            club=club,
            target_audience='all'
        ).order_by('-created_date')[:3]
        
        context.update({
            'has_pending_request': has_pending_request,
            'is_member': is_member,
            'upcoming_events': upcoming_events,
            'total_events_count': total_events_count,
            'announcements': announcements,
            'member_count': club.clubmember_set.filter(status='approved').count(),
            'can_request_membership': user.is_authenticated and not user.is_activity_center_staff and not has_pending_request and not is_member,
        })
        return context

class PublicClubEventsView(generic.ListView):
    template_name = "leads/public_club_events.html"
    context_object_name = "events"
    paginate_by = 20
    
    def get_queryset(self):
        club_pk = self.kwargs['club_pk']
        self.club = get_object_or_404(Club, pk=club_pk, status='approved')
        
        # Show only public approved events for non-authenticated users
        # Show all approved events for authenticated users
        if self.request.user.is_authenticated:
            queryset = Event.objects.filter(
                club=self.club,
                status='approved'
            )
        else:
            queryset = Event.objects.filter(
                club=self.club,
                status='approved',
                is_public=True
            )
        
        # Optional search within club events
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(description__icontains=search) |
                Q(location__icontains=search)
            )
        
        return queryset.order_by('date_time')  # Show upcoming first
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['club'] = self.club
        context['search_query'] = self.request.GET.get('search', '')
        
        # Separate upcoming and past events
        now = timezone.now()
        all_events = self.get_queryset()
        context['upcoming_events'] = all_events.filter(date_time__gte=now).order_by('date_time')
        context['past_events'] = all_events.filter(date_time__lt=now).order_by('-date_time')
        
        # Check if user is a member of this club (for additional context)
        if self.request.user.is_authenticated and not self.request.user.is_activity_center_staff:
            context['is_member'] = ClubMember.objects.filter(
                user=self.request.user, 
                club=self.club, 
                status='approved'
            ).exists()
        else:
            context['is_member'] = False
        
        return context

class PublicEventDetailView(generic.DetailView):
    template_name = "leads/public_event_detail.html"
    context_object_name = "event"
    
    def get_queryset(self):
        # Supreme Admins can see ALL events (for management purposes)
        if self.request.user.is_superuser:
            return Event.objects.all()
        # Only show approved public events for regular users
        return Event.objects.filter(status='approved', is_public=True)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event = self.get_object()
        user = self.request.user
        
        # Check registration status for authenticated users
        is_registered = False
        registration = None
        can_register = False
        
        if user.is_authenticated and not user.is_activity_center_staff:
            try:
                registration = EventRegistration.objects.get(user=user, event=event)
                is_registered = True
            except EventRegistration.DoesNotExist:
                pass
            
            # Can only register for approved events
            can_register = (
                event.status == 'approved' and
                event.is_registration_open and 
                not is_registered and
                event.date_time > timezone.now()
            )
        
        # Check if user can provide feedback (only for authenticated users)
        can_feedback = False
        if user.is_authenticated:
            can_feedback = (
                is_registered and 
                event.date_time < timezone.now() and
                not EventFeedback.objects.filter(user=user, event=event).exists()
            )
        
        # Check if user is a member of the club (for additional context)
        is_club_member = False
        if user.is_authenticated and not user.is_activity_center_staff:
            is_club_member = ClubMember.objects.filter(
                user=user, 
                club=event.club, 
                status='approved'
            ).exists()
        
        context.update({
            'is_registered': is_registered,
            'registration': registration,
            'can_register': can_register,
            'can_feedback': can_feedback,
            'is_club_member': is_club_member,
            'registration_count': event.registration_count,
            'is_full': event.is_full,
            'progress_percentage': round((event.registration_count / event.capacity * 100) if event.capacity > 0 else 0),
        })
        return context

class MembershipRequestListView(SupremeAdminRequiredMixin, generic.ListView):
    template_name = "leads/membership_request_list.html"
    context_object_name = "requests"
    paginate_by = 20
    
    def get_queryset(self):
        # Supreme Admins see ALL requests across ALL organizations
        # Regular Activity Center Staff see only requests for their organization
        user = self.request.user
        
        if user.is_supreme_admin or user.is_superuser:
            # Supreme Admins can see ALL membership requests system-wide
            return MembershipRequest.objects.filter(
                status__in=['pending', 'in_progress']
            ).select_related('user', 'club', 'club__organization').order_by('-request_date')
        else:
            # Regular Activity Center Staff see only their organization's requests
            return MembershipRequest.objects.filter(
                club__organization=user.userprofile,
                status__in=['pending', 'in_progress']
            ).select_related('user', 'club').order_by('-request_date')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get comprehensive statistics for the dashboard
        if user.is_supreme_admin or user.is_superuser:
            # Supreme Admins see system-wide statistics
            all_requests = MembershipRequest.objects.all()
            context['is_supreme_admin_view'] = True
        else:
            # Regular Activity Center Staff see only their organization's statistics
            all_requests = MembershipRequest.objects.filter(
                club__organization=user.userprofile
            )
            context['is_supreme_admin_view'] = False
        
        # Today's statistics
        today = timezone.now().date()
        approved_today = all_requests.filter(
            status='approved',
            processed_date__date=today
        ).count()
        
        # Active students count
        active_students = User.objects.filter(
            is_club_member=True,
            last_login__gte=timezone.now() - timedelta(days=30)
        ).count()
        
        # This month's requests
        this_month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        requests_this_month = all_requests.filter(
            request_date__gte=this_month_start
        ).count()
        
        # Auto-cleanup old processed requests (older than 30 days) to keep database clean
        cutoff_date = timezone.now() - timedelta(days=30)
        old_processed_requests = all_requests.filter(
            status__in=['approved', 'rejected'],
            processed_date__lt=cutoff_date
        )
        
        # Archive old requests instead of deleting (for audit trail)
        archived_count = old_processed_requests.count()
        if archived_count > 0:
            # You could move these to an archive table or just mark them as archived
            # For now, we'll keep them but they won't show in normal queries
            old_processed_requests.update(archived=True)
        
        context.update({
            'total_requests': all_requests.filter(archived=False).count(),
            'pending_requests': all_requests.filter(status='pending', archived=False).count(),
            'in_progress_requests': all_requests.filter(status='in_progress', archived=False).count(),
            'approved_requests': all_requests.filter(status='approved', archived=False).count(),
            'rejected_requests': all_requests.filter(status='rejected', archived=False).count(),
            'approved_today': approved_today,
            'active_students': active_students,
            'requests_this_month': requests_this_month,
            'archived_count': archived_count,
        })
        
        return context

class MembershipRequestDetailView(SupremeAdminRequiredMixin, generic.DetailView):
    template_name = "leads/membership_request_detail.html"
    context_object_name = "request"
    
    def get_queryset(self):
        # Allow access to membership requests for viewing, regardless of status
        user = self.request.user
        
        if user.is_supreme_admin or user.is_superuser:
            # Supreme Admins can access ALL membership requests system-wide
            return MembershipRequest.objects.all().select_related('user', 'club', 'club__organization', 'processed_by')
        else:
            # Regular Activity Center Staff can only access their organization's requests
            return MembershipRequest.objects.filter(
                club__organization=user.userprofile
            ).select_related('user', 'club', 'processed_by')
    
    def get_object(self, queryset=None):
        """
        Override to provide better error handling and automatic fallback
        """
        if queryset is None:
            queryset = self.get_queryset()
        
        pk = self.kwargs.get(self.pk_url_kwarg)
        
        try:
            obj = queryset.get(pk=pk)
            return obj
        except MembershipRequest.DoesNotExist:
            # If the specific request doesn't exist, redirect to list with error message
            messages.error(self.request, f"Membership request #{pk} not found or you don't have permission to view it.")
            return None
    
    def get(self, request, *args, **kwargs):
        """
        Override GET to handle missing objects gracefully
        """
        self.object = self.get_object()
        if self.object is None:
            return redirect('leads:membership_request_list')
        
        context = self.get_context_data(object=self.object)
        return self.render_to_response(context)
    
    def post(self, request, pk):
        """
        Automated membership request processing with comprehensive error handling
        """
        try:
            if request.user.is_supreme_admin or request.user.is_superuser:
                # Supreme Admins can process ANY membership request
                membership_request = MembershipRequest.objects.select_related(
                    'user', 'club', 'club__organization'
                ).get(pk=pk)
            else:
                # Regular Activity Center Staff can only process their organization's requests
                membership_request = MembershipRequest.objects.select_related(
                    'user', 'club', 'club__organization'
                ).get(
                    pk=pk, 
                    club__organization=request.user.userprofile
                )
        except MembershipRequest.DoesNotExist:
            messages.error(request, f"Membership request #{pk} not found or you don't have permission to process it.")
            return redirect('leads:membership_request_list')
        
        # Automatic status validation - prevent processing already processed requests
        if membership_request.status not in ['pending', 'in_progress']:
            messages.warning(
                request, 
                f"This membership request has already been {membership_request.status} "
                f"by {membership_request.processed_by.get_full_name() or membership_request.processed_by.username} "
                f"on {membership_request.processed_date.strftime('%B %d, %Y at %I:%M %p')}."
            )
            return redirect('leads:membership_request_list')
        
        action = request.POST.get('action')
        
        if action not in ['approve', 'reject', 'in_progress']:
            messages.error(request, "Invalid action specified.")
            return redirect('leads:membership_request_detail', pk=pk)
        
        # Process the request automatically
        try:
            if action == 'approve':
                self._approve_membership_request(membership_request, request.user)
                messages.success(
                    request, 
                    f"✅ Membership approved! {membership_request.user.get_full_name() or membership_request.user.username} "
                    f"is now a member of {membership_request.club.name}."
                )
            elif action == 'reject':
                self._reject_membership_request(membership_request, request.user)
                messages.warning(
                    request, 
                    f"❌ Membership request rejected for {membership_request.user.get_full_name() or membership_request.user.username}."
                )
            elif action == 'in_progress':
                self._mark_membership_request_in_progress(membership_request, request.user)
                messages.info(
                    request, 
                    f"🔄 Membership request for {membership_request.user.get_full_name() or membership_request.user.username} "
                    f"has been marked as in progress."
                )
                
        except Exception as e:
            messages.error(request, f"An error occurred while processing the request: {str(e)}")
            return redirect('leads:membership_request_detail', pk=pk)
        
        # Automatically redirect to list (request will be removed from pending list)
        return redirect('leads:membership_request_list')
    
    def _approve_membership_request(self, membership_request, processed_by):
        """
        Automated approval process with all necessary updates
        """
        from django.db import transaction
        
        with transaction.atomic():
            # Update membership request status
            membership_request.status = 'approved'
            membership_request.processed_by = processed_by
            membership_request.processed_date = timezone.now()
            membership_request.save()
            
            # Automatically create or update ClubMember record
            club_member, created = ClubMember.objects.get_or_create(
                user=membership_request.user,
                club=membership_request.club,
                defaults={
                    'organization': processed_by.userprofile,
                    'status': 'approved',
                    'joined_date': timezone.now(),
                }
            )
            
            # If member already existed but was not approved, update status
            if not created and club_member.status != 'approved':
                club_member.status = 'approved'
                club_member.joined_date = timezone.now()
                club_member.save()
            
            # Automatically send approval email (non-blocking)
            try:
                send_mail(
                    subject=f"🎉 Welcome to {membership_request.club.name}!",
                    message=f"""
Congratulations {membership_request.user.get_full_name() or membership_request.user.username}!

Your membership request for {membership_request.club.name} has been approved. 

You now have access to:
• Club events and activities
• Member announcements
• Club resources and materials

Welcome to the team!

Best regards,
{membership_request.club.name} Leadership Team
                    """.strip(),
                    from_email="clubs@university.edu",
                    recipient_list=[membership_request.user.email],
                    fail_silently=True  # Don't break the process if email fails
                )
            except Exception:
                pass  # Email failure shouldn't break the approval process
    
    def _reject_membership_request(self, membership_request, processed_by):
        """
        Automated rejection process
        """
        from django.db import transaction
        
        with transaction.atomic():
            # Update membership request status
            membership_request.status = 'rejected'
            membership_request.processed_by = processed_by
            membership_request.processed_date = timezone.now()
            membership_request.save()
            
            # Automatically send rejection email (non-blocking)
            try:
                send_mail(
                    subject=f"Membership Application Update - {membership_request.club.name}",
                    message=f"""
Dear {membership_request.user.get_full_name() or membership_request.user.username},

Thank you for your interest in joining {membership_request.club.name}.

After careful consideration, we are unable to approve your membership application at this time. This decision may be based on various factors including current capacity, specific requirements, or club policies.

We encourage you to:
• Explore other clubs that might be a good fit
• Consider reapplying in the future
• Contact the club leadership if you have questions

Thank you for your understanding.

Best regards,
{membership_request.club.name} Leadership Team
                    """.strip(),
                    from_email="clubs@university.edu",
                    recipient_list=[membership_request.user.email],
                    fail_silently=True  # Don't break the process if email fails
                )
            except Exception:
                pass  # Email failure shouldn't break the rejection process

    def _mark_membership_request_in_progress(self, membership_request, processed_by):
        """
        Mark membership request as in progress
        """
        from django.db import transaction
        
        with transaction.atomic():
            # Update membership request status
            membership_request.status = 'in_progress'
            membership_request.processed_by = processed_by
            membership_request.processed_date = timezone.now()
            membership_request.save()
            
            # Send notification email to user (non-blocking)
            try:
                send_mail(
                    subject=f"Membership Application Update - {membership_request.club.name}",
                    message=f"""
Dear {membership_request.user.get_full_name() or membership_request.user.username},

Your membership request for {membership_request.club.name} is now being reviewed.

Status: In Progress
Processed by: {processed_by.get_full_name() or processed_by.username}
Date: {membership_request.processed_date.strftime('%B %d, %Y at %I:%M %p')}

Your application is currently under review by the club leadership. We will notify you once a final decision has been made.

Thank you for your patience.

Best regards,
{membership_request.club.name} Leadership Team
                    """.strip(),
                    from_email="clubs@university.edu",
                    recipient_list=[membership_request.user.email],
                    fail_silently=True  # Don't break the process if email fails
                )
            except Exception:
                pass  # Email failure shouldn't break the process

class PromoteMemberToLeaderView(OrganizorAndLoginRequiredMixin, generic.FormView):
    template_name = "leads/promote_member_to_leader.html"
    form_class = PromoteMemberToLeaderForm
    
    def get_form_kwargs(self, **kwargs):
        kwargs = super(PromoteMemberToLeaderView, self).get_form_kwargs(**kwargs)
        kwargs.update({
            "request": self.request
        })
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        member = get_object_or_404(ClubMember, pk=self.kwargs['pk'], organization=self.request.user.userprofile)
        context['member'] = member
        return context
    
    def get_success_url(self):
        return reverse("leads:club_leader_list")
    
    def form_valid(self, form):
        club = form.cleaned_data["club"]
        member = get_object_or_404(ClubMember, pk=self.kwargs['pk'], organization=self.request.user.userprofile)
        
        # Check if user is already a club leader
        if hasattr(member.user, 'clubleader'):
            messages.error(self.request, f"{member.user.get_full_name() or member.user.username} is already a club leader!")
            return super(PromoteMemberToLeaderView, self).form_invalid(form)
        
        # Check if the selected club already has a leader
        if club.leader:
            messages.error(self.request, f"Club '{club.name}' already has a leader: {club.leader.user.get_full_name() or club.leader.user.username}")
            return super(PromoteMemberToLeaderView, self).form_invalid(form)
        
        # Create ClubLeader record
        club_leader = ClubLeader.objects.create(
            user=member.user,
            organization=self.request.user.userprofile,
            club=club
        )
        
        # Update user role
        member.user.is_club_leader = True
        member.user.save()
        
        # Assign the leader to the club
        club.leader = club_leader
        club.save()
        
        # Update the member's club_leader field
        member.club_leader = club_leader
        member.save()
        
        messages.success(
            self.request, 
            f"{member.user.get_full_name() or member.user.username} has been promoted to leader of {club.name}!"
        )
        return super(PromoteMemberToLeaderView, self).form_valid(form)

class PublicEventsView(generic.ListView):
    template_name = "leads/public_events.html"
    context_object_name = "events"
    paginate_by = 12
    
    def get_queryset(self):
        # Show only public approved events
        queryset = Event.objects.filter(
            status='approved',
            is_public=True,
            date_time__gte=timezone.now()
        ).select_related('club').order_by('date_time')
        
        # Limit events for non-authenticated users to encourage login
        if not self.request.user.is_authenticated:
            queryset = queryset[:6]  # Show only 6 events for preview
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get total count of public events
        total_public_events = Event.objects.filter(
            status='approved',
            is_public=True,
            date_time__gte=timezone.now()
        ).count()
        
        # Get total count of all public events (including past)
        all_public_events = Event.objects.filter(
            status='approved',
            is_public=True
        ).count()
        
        context.update({
            'total_public_events': total_public_events,
            'all_public_events': all_public_events,
            'is_preview': not self.request.user.is_authenticated,
            'events_shown': self.get_queryset().count(),
        })
        
        return context

class ActivityCenterStaffSignupView(generic.CreateView):
    template_name = 'registration/activity_center_staff_signup.html'
    form_class = ActivityCenterStaffSignupForm
    
    def get_success_url(self):
        return reverse("login") + "?admin=true"
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Activity Center Staff account created successfully! You can now log in with admin access.")
        return response

class ClubLeaderSignupView(generic.CreateView):
    template_name = 'registration/club_leader_signup.html'
    form_class = ClubLeaderSignupForm
    
    def get_success_url(self):
        return reverse("login")
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Club Leader account created successfully! You can now log in and start managing clubs.")
        return response

class ClubLeaderDashboardView(ClubLeaderRequiredMixin, generic.TemplateView):
    template_name = "leads/club_leader_dashboard.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get clubs this leader manages (only their assigned clubs)
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        # Get clubs created by this user
        created_clubs = Club.objects.filter(created_by=user)
        
        # Combine both querysets - ONLY clubs they have authority over
        all_user_clubs = (managed_clubs | created_clubs).distinct()
        
        # Get ONLY approved clubs for "Active Clubs" count in Member Overview
        active_clubs = all_user_clubs.filter(status='approved')
        
        # Get pending membership requests ONLY for user's clubs
        pending_membership_requests = MembershipRequest.objects.filter(
            club__in=all_user_clubs,
            status='pending'
        ).select_related('user', 'club').order_by('-request_date')[:10]
        
        # Get pending club creation requests by this user (requires Supreme Admin approval)
        pending_club_requests = Club.objects.filter(
            created_by=user,
            status='pending'
        ).order_by('-created_date')
        
        # Get pending event creation requests for user's clubs (requires Supreme Admin approval)
        pending_event_requests = Event.objects.filter(
            created_by=user,
            status='pending'
        ).select_related('club').order_by('-created_date')
        
        # Calculate total pending requests requiring Supreme Admin approval
        total_pending_requests = (
            pending_membership_requests.count() + 
            pending_club_requests.count() + 
            pending_event_requests.count()
        )
        
        context.update({
            'managed_clubs': managed_clubs,
            'created_clubs': created_clubs,
            'all_user_clubs': all_user_clubs,
            'active_clubs': active_clubs,  # Only approved clubs for Member Overview
            'pending_membership_requests': pending_membership_requests,
            'pending_club_requests': pending_club_requests,
            'pending_event_requests': pending_event_requests,
            'total_pending_requests': total_pending_requests,
            'upcoming_events': Event.objects.filter(
                club__in=all_user_clubs,
                status='approved',  # Only count approved events to match events calendar
                date_time__gte=timezone.now()
            ).select_related('club').order_by('date_time')[:5],
            'total_clubs': all_user_clubs.count(),
            'total_members': ClubMember.objects.filter(
                club__in=all_user_clubs,
                status='approved'
            ).exclude(user=user).count(),  # Exclude the club leader from member count
        })
        
        return context


class ClubCreateRequestView(ClubLeaderRequiredMixin, generic.CreateView):
    """Club Leaders can request to create new clubs - requires Supreme Admin approval"""
    model = Club
    template_name = "leads/club_create_request.html"
    fields = ['name', 'description', 'contact_email', 'logo']
    
    def form_valid(self, form):
        # Set the club creator, organization, and status
        form.instance.created_by = self.request.user
        form.instance.organization = self.request.user.userprofile  # Fix: Add missing organization
        form.instance.status = 'pending'  # Requires Supreme Admin approval
        
        # Create the club
        response = super().form_valid(form)
        
        # Send notification to Supreme Admin
        # TODO: Implement email notification to Supreme Admin
        
        messages.success(
            self.request, 
            f'Club creation request for "{form.instance.name}" has been submitted. '
            'It will be reviewed by the Supreme Administrator.'
        )
        
        return response
    
    def get_success_url(self):
        return reverse_lazy('leads:club_leader_dashboard')


class EventCreateRequestView(ClubLeaderRequiredMixin, generic.CreateView):
    """Club Leaders can request to create events - requires Supreme Admin approval"""
    model = Event
    template_name = "leads/event_create_request.html"
    fields = ['title', 'description', 'date_time', 'end_time', 'location', 'capacity', 'registration_deadline', 'event_image', 'is_public', 'requires_registration', 'club']
    
    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Restrict club choices to only clubs this leader manages
        user = self.request.user
        
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader, status='approved')
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user, status='approved')
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        form.fields['club'].queryset = user_clubs
        return form
    
    def form_valid(self, form):
        # Set the event creator and status
        form.instance.created_by = self.request.user
        form.instance.status = 'pending'  # Requires Supreme Admin approval
        
        # Create the event
        response = super().form_valid(form)
        
        # Send notification to Supreme Admin
        # TODO: Implement email notification to Supreme Admin
        
        messages.success(
            self.request, 
            f'Event creation request for "{form.instance.title}" has been submitted. '
            'It will be reviewed by the Supreme Administrator.'
        )
        
        return response
    
    def get_success_url(self):
        return reverse_lazy('leads:club_leader_dashboard')


class ClubMembersOnlyView(ClubLeaderRequiredMixin, generic.ListView):
    """View for Club Leaders to see ONLY members of clubs they lead"""
    model = ClubMember
    template_name = "leads/club_members_only.html"
    context_object_name = 'members'
    paginate_by = 20
    
    def get_queryset(self):
        club_id = self.kwargs.get('club_id')
        user = self.request.user
        
        # Verify this user has authority over this club
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        # Check if the requested club is in user's authorized clubs
        if not user_clubs.filter(id=club_id).exists():
            raise PermissionDenied("You don't have authority over this club.")
        
        # Return only members of this specific club
        return ClubMember.objects.filter(
            club_id=club_id,
            status='approved'
        ).select_related('user', 'club').order_by('-joined_date')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club_id = self.kwargs.get('club_id')
        context['club'] = get_object_or_404(Club, id=club_id)
        
        # Add message statistics for each member
        members = context['members']
        for member in members:
            # Get message count between leader and this member
            total_messages = MemberMessage.objects.filter(
                Q(sender=self.request.user, recipient=member.user, club_id=club_id) |
                Q(sender=member.user, recipient=self.request.user, club_id=club_id)
            ).count()
            
            # Get latest message between them
            latest_message = MemberMessage.objects.filter(
                Q(sender=self.request.user, recipient=member.user, club_id=club_id) |
                Q(sender=member.user, recipient=self.request.user, club_id=club_id)
            ).order_by('-created_at').first()
            
            # Get unread messages from member to leader
            unread_from_member = MemberMessage.objects.filter(
                sender=member.user,
                recipient=self.request.user,
                club_id=club_id,
                status='unread'
            ).count()
            
            # Attach stats to member object
            member.message_stats = {
                'total_messages': total_messages,
                'latest_message': latest_message,
                'unread_from_member': unread_from_member,
                'has_conversation': total_messages > 0
            }
        
        return context

class ClubLeaderAllMembersView(ClubLeaderRequiredMixin, generic.ListView):
    """View for Club Leaders to see ALL members from ALL clubs they lead"""
    model = ClubMember
    template_name = "leads/club_leader_all_members.html"
    context_object_name = 'members'
    paginate_by = 25
    
    def get_queryset(self):
        user = self.request.user
        
        # Get clubs this leader manages
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        # Get clubs created by this user
        created_clubs = Club.objects.filter(created_by=user)
        
        # Combine both querysets - ONLY clubs they have authority over
        all_user_clubs = (managed_clubs | created_clubs).distinct()
        
        # Get all approved members from all their clubs
        queryset = ClubMember.objects.filter(
            club__in=all_user_clubs,
            status='approved'
        ).select_related('user', 'club').order_by('club__name', '-joined_date')
        
        # Add search functionality
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(user__first_name__icontains=search) |
                Q(user__last_name__icontains=search) |
                Q(user__username__icontains=search) |
                Q(user__email__icontains=search) |
                Q(club__name__icontains=search)
            )
        
        # Add club filter
        club_filter = self.request.GET.get('club', '')
        if club_filter:
            try:
                club_id = int(club_filter)
                if all_user_clubs.filter(id=club_id).exists():
                    queryset = queryset.filter(club_id=club_id)
            except (ValueError, TypeError):
                pass
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get clubs this leader manages for context
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        all_user_clubs = (managed_clubs | created_clubs).distinct()
        
        # Calculate statistics
        total_members = ClubMember.objects.filter(
            club__in=all_user_clubs,
            status='approved'
        ).exclude(user=user).count()  # Exclude the leader from count
        
        # Members by club
        members_by_club = {}
        for club in all_user_clubs:
            member_count = ClubMember.objects.filter(
                club=club,
                status='approved'
            ).exclude(user=user).count()
            members_by_club[club] = member_count
            # Add member count directly to club object for template access
            club.member_count_for_leader = member_count
        
        # Recent members (last 30 days)
        recent_members = ClubMember.objects.filter(
            club__in=all_user_clubs,
            status='approved',
            joined_date__gte=timezone.now() - timedelta(days=30)
        ).exclude(user=user).count()
        
        # Active members (those who have logged in recently)
        active_members = ClubMember.objects.filter(
            club__in=all_user_clubs,
            status='approved',
            user__last_login__gte=timezone.now() - timedelta(days=30)
        ).exclude(user=user).count()
        
        context.update({
            'all_user_clubs': all_user_clubs,
            'total_members': total_members,
            'members_by_club': members_by_club,
            'recent_members': recent_members,
            'active_members': active_members,
            'search_query': self.request.GET.get('search', ''),
            'club_filter': self.request.GET.get('club', ''),
            'total_clubs': all_user_clubs.count(),
        })
        
        return context

class SystemReportsView(ActivityCenterStaffRequiredMixin, TemplateView):
    template_name = 'leads/system_reports.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Club Analytics
        total_clubs = Club.objects.count()
        approved_clubs = Club.objects.filter(status='approved').count()
        pending_clubs = Club.objects.filter(status='pending').count()
        rejected_clubs = Club.objects.filter(status='rejected').count()
        
        # Event Analytics
        total_events = Event.objects.count()
        approved_events = Event.objects.filter(status='approved').count()
        pending_events = Event.objects.filter(status='pending').count()
        upcoming_events = Event.objects.filter(
            status='approved',
            date_time__gte=timezone.now()
        ).count()
        
        # Membership Analytics
        total_members = User.objects.filter(is_club_member=True).count()
        total_leaders = User.objects.filter(is_club_leader=True).count()
        total_staff = User.objects.filter(is_activity_center_staff=True).count()
        
        # Monthly trends (last 6 months)
        six_months_ago = timezone.now() - timedelta(days=180)
        monthly_clubs = []
        monthly_events = []
        monthly_members = []
        
        for i in range(6):
            month_start = six_months_ago + timedelta(days=30*i)
            month_end = month_start + timedelta(days=30)
            
            clubs_count = Club.objects.filter(
                created_date__gte=month_start,
                created_date__lt=month_end
            ).count()
            
            events_count = Event.objects.filter(
                created_date__gte=month_start,
                created_date__lt=month_end
            ).count()
            
            members_count = User.objects.filter(
                date_joined__gte=month_start,
                date_joined__lt=month_end,
                is_club_member=True
            ).count()
            
            monthly_clubs.append({
                'month': month_start.strftime('%b %Y'),
                'count': clubs_count
            })
            monthly_events.append({
                'month': month_start.strftime('%b %Y'),
                'count': events_count
            })
            monthly_members.append({
                'month': month_start.strftime('%b %Y'),
                'count': members_count
            })
        
        # Top performing clubs - use database annotations with different names
        top_clubs = Club.objects.filter(status='approved').annotate(
            total_members_count=Count('clubmember', filter=Q(clubmember__status='approved')),
            total_events_count=Count('event', filter=Q(event__status='approved'))
        ).order_by('-total_members_count', '-total_events_count')[:10]
        
        # Recent activity
        recent_activity = []
        
        # Recent club registrations
        recent_clubs = Club.objects.order_by('-created_date')[:5]
        for club in recent_clubs:
            recent_activity.append({
                'type': 'club',
                'action': f'New club registration: {club.name}',
                'date': club.created_date,
                'status': club.status
            })
        
        # Recent events
        recent_events = Event.objects.order_by('-created_date')[:5]
        for event in recent_events:
            recent_activity.append({
                'type': 'event',
                'action': f'Event proposal: {event.title}',
                'date': event.created_date,
                'status': event.status
            })
        
        # Sort by date
        recent_activity.sort(key=lambda x: x['date'], reverse=True)
        recent_activity = recent_activity[:10]
        
        context.update({
            'total_clubs': total_clubs,
            'approved_clubs': approved_clubs,
            'pending_clubs': pending_clubs,
            'rejected_clubs': rejected_clubs,
            'total_events': total_events,
            'approved_events': approved_events,
            'pending_events': pending_events,
            'upcoming_events': upcoming_events,
            'total_members': total_members,
            'total_leaders': total_leaders,
            'total_staff': total_staff,
            'monthly_clubs': monthly_clubs,
            'monthly_events': monthly_events,
            'monthly_members': monthly_members,
            'top_clubs': top_clubs,
            'recent_activity': recent_activity,
        })
        
        return context


class UserManagementView(ActivityCenterStaffRequiredMixin, ListView):
    model = User
    template_name = 'leads/user_management.html'
    context_object_name = 'users'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = User.objects.exclude(is_agent=True).order_by('-date_joined')
        
        # Filter by role
        role = self.request.GET.get('role')
        if role == 'staff':
            queryset = queryset.filter(
                Q(is_activity_center_staff=True) | 
                Q(is_supreme_admin=True) | 
                Q(is_superuser=True)
            )
        elif role == 'leaders':
            queryset = queryset.filter(is_club_leader=True)
        elif role == 'students':
            queryset = queryset.exclude(
                Q(is_activity_center_staff=True) | 
                Q(is_supreme_admin=True) | 
                Q(is_superuser=True) | 
                Q(is_club_leader=True)
            )
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['role_filter'] = self.request.GET.get('role', '')
        context['search_query'] = self.request.GET.get('search', '')
        
        # User statistics (excluding agents) - simplified to three roles
        all_users = User.objects.exclude(is_agent=True)
        context['total_users'] = all_users.count()
        context['admin_count'] = all_users.filter(
            Q(is_activity_center_staff=True) | 
            Q(is_supreme_admin=True) | 
            Q(is_superuser=True)
        ).count()
        context['leader_count'] = all_users.filter(is_club_leader=True).count()
        context['student_count'] = all_users.exclude(
            Q(is_activity_center_staff=True) | 
            Q(is_supreme_admin=True) | 
            Q(is_superuser=True) | 
            Q(is_club_leader=True)
        ).count()
        
        return context


class SystemSecurityView(ActivityCenterStaffRequiredMixin, TemplateView):
    template_name = 'leads/system_security.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Security metrics
        context['total_users'] = User.objects.count()
        context['active_sessions'] = User.objects.filter(last_login__gte=timezone.now() - timedelta(days=30)).count()
        context['admin_users'] = User.objects.filter(is_superuser=True).count()
        context['staff_users'] = User.objects.filter(is_activity_center_staff=True).count()
        
        # Recent login activity
        recent_logins = User.objects.filter(
            last_login__isnull=False
        ).order_by('-last_login')[:20]
        
        context['recent_logins'] = recent_logins
        
        # System status
        context['system_status'] = {
            'database': 'operational',
            'user_auth': 'secure',
            'data_integrity': 'verified',
            'backup_status': 'current'
        }
        
        return context


class ResourceAllocationView(ActivityCenterStaffRequiredMixin, TemplateView):
    template_name = 'leads/resource_allocation.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Upcoming events requiring resources
        upcoming_events = Event.objects.filter(
            status='approved',
            date_time__gte=timezone.now(),
            date_time__lte=timezone.now() + timedelta(days=30)
        ).order_by('date_time')
        
        # Resource utilization
        total_events_this_month = Event.objects.filter(
            status='approved',
            date_time__month=timezone.now().month,
            date_time__year=timezone.now().year
        ).count()
        
        # Budget allocation (mock data - would integrate with actual budget system)
        budget_allocation = {
            'total_budget': 50000,
            'allocated': 32000,
            'remaining': 18000,
            'pending_requests': 8500
        }
        
        # Venue utilization
        venue_usage = {}
        for event in upcoming_events:
            venue = event.venue or 'TBD'
            if venue in venue_usage:
                venue_usage[venue] += 1
            else:
                venue_usage[venue] = 1
        
        context.update({
            'upcoming_events': upcoming_events,
            'total_events_this_month': total_events_this_month,
            'budget_allocation': budget_allocation,
            'venue_usage': venue_usage,
        })
        
        return context


class ComplianceMonitoringView(ActivityCenterStaffRequiredMixin, TemplateView):
    template_name = 'leads/compliance_monitoring.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Compliance checks
        clubs_needing_review = Club.objects.filter(
            status='approved',
            created_date__lt=timezone.now() - timedelta(days=90)
        )
        
        events_requiring_documentation = Event.objects.filter(
            status='approved',
            date_time__lt=timezone.now()
        )
        
        # Policy violations (mock data - would integrate with actual violation tracking)
        policy_violations = [
            {
                'club': 'Sample Club',
                'violation': 'Late event registration',
                'date': timezone.now() - timedelta(days=5),
                'severity': 'minor'
            }
        ]
        
        # Compliance metrics
        compliance_score = {
            'overall': 92,
            'documentation': 88,
            'event_reporting': 95,
            'policy_adherence': 90
        }
        
        context.update({
            'clubs_needing_review': clubs_needing_review,
            'events_requiring_documentation': events_requiring_documentation,
            'policy_violations': policy_violations,
            'compliance_score': compliance_score,
        })
        
        return context

# ================================ STUDENT-SPECIFIC VIEWS ================================

class MyMembershipsView(LoginRequiredMixin, generic.TemplateView):
    """Student view to see their own membership requests and approved memberships"""
    template_name = "leads/my_memberships.html"
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow students (non-organizers) to access this view
        if request.user.is_authenticated and request.user.is_activity_center_staff:
            return redirect('leads:admin_dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get user's membership requests (all statuses)
        membership_requests = MembershipRequest.objects.filter(
            user=user
        ).select_related('club').order_by('-request_date')
        
        # Get user's approved club memberships with additional data
        club_memberships = ClubMember.objects.filter(
            user=user, 
            status='approved'
        ).select_related('club').order_by('-joined_date')
        
        # Get statistics for membership requests
        pending_requests = membership_requests.filter(status='pending')
        approved_requests = membership_requests.filter(status='approved')
        rejected_requests = membership_requests.filter(status='rejected')
        
        # Enhanced statistics for student engagement
        user_clubs = Club.objects.filter(
            clubmember__user=user,
            clubmember__status='approved'
        ).distinct()
        
        # Get upcoming events from user's clubs
        from django.utils import timezone
        upcoming_events = Event.objects.filter(
            club__in=user_clubs,
            status='approved',
            date_time__gte=timezone.now()
        ).count()
        
        # Get total events user has attended/registered for
        user_event_registrations = EventRegistration.objects.filter(
            user=user
        ).count()
        
        # Get total members across all user's clubs
        total_fellow_members = ClubMember.objects.filter(
            club__in=user_clubs,
            status='approved'
        ).exclude(user=user).count()
        
        # Get recent activity - latest approved membership
        latest_membership = club_memberships.first()
        
        # Calculate membership duration for each club
        for membership in club_memberships:
            if membership.joined_date:
                # Ensure both dates are date objects for proper comparison
                current_date = timezone.now().date()
                joined_date = membership.joined_date
                
                # Convert datetime to date if necessary
                if hasattr(joined_date, 'date'):
                    joined_date = joined_date.date()
                
                duration = current_date - joined_date
                membership.duration_days = duration.days
                membership.duration_months = duration.days // 30
        
        # Get clubs by category for better organization
        clubs_by_category = {}
        for membership in club_memberships:
            category = membership.club.name[0].upper() if membership.club.name else "Other"
            if category not in clubs_by_category:
                clubs_by_category[category] = []
            clubs_by_category[category].append(membership)
        
        context.update({
            'membership_requests': membership_requests,
            'club_memberships': club_memberships,
            'pending_requests': pending_requests,
            'approved_requests': approved_requests,
            'rejected_requests': rejected_requests,
            'pending_count': pending_requests.count(),
            'approved_count': approved_requests.count(),
            'rejected_count': rejected_requests.count(),
            'total_memberships': club_memberships.count(),
            
            # Enhanced student-specific context
            'user_clubs': user_clubs,
            'upcoming_events_count': upcoming_events,
            'total_event_registrations': user_event_registrations,
            'total_fellow_members': total_fellow_members,
            'latest_membership': latest_membership,
            'clubs_by_category': clubs_by_category,
            
            # Additional engagement metrics
            'has_active_memberships': club_memberships.exists(),
            'has_pending_requests': pending_requests.exists(),
            'engagement_score': min(100, (club_memberships.count() * 20) + (user_event_registrations * 5)),
        })
        
        return context

class MyEventsView(LoginRequiredMixin, generic.ListView):
    """Student view to see events from their approved club memberships"""
    template_name = "leads/my_events.html"
    context_object_name = "events"
    paginate_by = 12
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow students (non-organizers) to access this view
        if request.user.is_authenticated and request.user.is_activity_center_staff:
            return redirect('leads:admin_dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        user = self.request.user
        
        # Get clubs user is an approved member of
        user_clubs = Club.objects.filter(
            clubmember__user=user,
            clubmember__status='approved'
        ).distinct()
        
        # Get events from user's clubs
        queryset = Event.objects.filter(
            club__in=user_clubs,
            status='approved'
        ).select_related('club').order_by('-date_time')
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get user's clubs for context
        user_clubs = Club.objects.filter(
            clubmember__user=user,
            clubmember__status='approved'
        ).distinct()
        
        # Get user's event registrations
        event_registrations = EventRegistration.objects.filter(
            user=user
        ).select_related('event', 'event__club')
        
        # Separate upcoming and past events
        now = timezone.now()
        upcoming_events = self.get_queryset().filter(date_time__gte=now)
        past_events = self.get_queryset().filter(date_time__lt=now)
        
        context.update({
            'user_clubs': user_clubs,
            'event_registrations': event_registrations,
            'upcoming_events': upcoming_events,
            'past_events': past_events,
            'upcoming_count': upcoming_events.count(),
            'past_count': past_events.count(),
            'total_clubs': user_clubs.count(),
        })
        
        return context

# ================================ /STUDENT-SPECIFIC VIEWS ================================

class EventCancelView(ClubLeaderRequiredMixin, generic.DetailView):
    """Club Leaders can cancel events with reasons"""
    model = Event
    template_name = "leads/event_cancel.html"
    context_object_name = "event"
    
    def get_queryset(self):
        user = self.request.user
        
        # Get clubs this leader manages
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        # Only allow cancelling approved events from their clubs
        return Event.objects.filter(
            club__in=user_clubs,
            status='approved'
        )
    
    def post(self, request, pk):
        event = get_object_or_404(self.get_queryset(), pk=pk)
        cancellation_reason = request.POST.get('cancellation_reason', '')
        
        if not cancellation_reason.strip():
            messages.error(request, "Please provide a reason for cancelling this event.")
            return redirect('leads:event_cancel', pk=pk)
        
        # Update event status to cancelled
        event.status = 'cancelled'
        event.rejection_reason = cancellation_reason  # Reuse this field for cancellation reason
        event.save()
        
        # Send notification emails to registered participants
        registrations = EventRegistration.objects.filter(event=event, status='registered')
        participant_emails = [reg.user.email for reg in registrations if reg.user.email]
        
        if participant_emails:
            try:
                send_mail(
                    subject=f"Event Cancelled: {event.title}",
                    message=f"""
Dear Participant,

We regret to inform you that the event "{event.title}" scheduled for {event.date_time.strftime('%B %d, %Y at %I:%M %p')} has been cancelled.

Reason for cancellation:
{cancellation_reason}

We apologize for any inconvenience this may cause. Please stay tuned for future events from {event.club.name}.

Best regards,
{event.club.name} Leadership Team
                    """.strip(),
                    from_email="events@clubmgmt.com",
                    recipient_list=participant_emails,
                    fail_silently=True
                )
            except Exception:
                pass  # Don't break the process if email fails
        
        messages.success(
            request, 
            f'Event "{event.title}" has been cancelled. All registered participants have been notified.'
        )
        
        return redirect('leads:club_events', club_pk=event.club.pk)


class UserPromotionView(ActivityCenterStaffRequiredMixin, View):
    """Supreme Admin view to promote users between roles"""
    
    def post(self, request):
        user_id = request.POST.get('user_id')
        action = request.POST.get('action')
        
        try:
            user = User.objects.get(id=user_id)
            
            # Prevent promoting superusers or self
            if user.is_superuser or user == request.user:
                return JsonResponse({
                    'success': False, 
                    'message': 'Cannot modify superuser accounts or your own account.'
                })
            
            success_message = ""
            
            if action == 'promote_to_leader':
                # Student → Club Leader
                if not user.is_club_leader:
                    user.is_club_leader = True
                    user.save()
                    
                    # Create ClubLeader profile if it doesn't exist
                    from .models import ClubLeader
                    if not hasattr(user, 'clubleader'):
                        ClubLeader.objects.create(
                            user=user,
                            organization=request.user.userprofile
                        )
                    
                    success_message = f"✅ {user.get_full_name() or user.username} promoted to Club Leader"
                else:
                    return JsonResponse({
                        'success': False, 
                        'message': 'User is already a Club Leader.'
                    })
                    
            elif action == 'promote_to_admin':
                # Club Leader → Supreme Admin
                if user.is_club_leader and not user.is_activity_center_staff:
                    user.is_activity_center_staff = True
                    user.is_supreme_admin = True
                    user.save()
                    success_message = f"⬆️ {user.get_full_name() or user.username} promoted to Supreme Admin"
                elif not user.is_club_leader:
                    return JsonResponse({
                        'success': False, 
                        'message': 'User must be a Club Leader first.'
                    })
                else:
                    return JsonResponse({
                        'success': False, 
                        'message': 'User is already a Supreme Admin.'
                    })
                    
            elif action == 'demote_to_leader':
                # Supreme Admin → Club Leader
                if user.is_activity_center_staff:
                    user.is_activity_center_staff = False
                    user.is_supreme_admin = False
                    user.save()
                    success_message = f"↘️ {user.get_full_name() or user.username} demoted to Club Leader"
                else:
                    return JsonResponse({
                        'success': False, 
                        'message': 'User is not a Supreme Admin.'
                    })
                    
            elif action == 'demote_to_student':
                # Club Leader → Student
                if user.is_club_leader:
                    user.is_club_leader = False
                    user.save()
                    success_message = f"↓ {user.get_full_name() or user.username} demoted to Student"
                else:
                    return JsonResponse({
                        'success': False, 
                        'message': 'User is not a Club Leader.'
                    })
            else:
                return JsonResponse({
                    'success': False, 
                    'message': 'Invalid promotion action.'
                })
            
            return JsonResponse({
                'success': True, 
                'message': success_message,
                'new_roles': self._get_user_roles(user)
            })
            
        except User.DoesNotExist:
            return JsonResponse({
                'success': False, 
                'message': 'User not found.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False, 
                'message': f'An error occurred: {str(e)}'
            })
    
    def _get_user_roles(self, user):
        """Helper method to get user's current roles"""
        roles = []
        if user.is_superuser:
            roles.append('Superuser')
        if user.is_supreme_admin:
            roles.append('Supreme Admin')
        if user.is_activity_center_staff:
            roles.append('Staff')
        if user.is_club_leader:
            roles.append('Leader')
        if user.is_club_member:
            roles.append('Member')
        if user.is_agent:
            roles.append('Agent')
        if not roles or (len(roles) == 1 and 'Member' in roles):
            roles.append('Student')
        return roles

class UserDeletionView(ActivityCenterStaffRequiredMixin, View):
    """Supreme Admin view to permanently delete user accounts"""
    
    def post(self, request):
        user_id = request.POST.get('user_id')
        
        try:
            user = User.objects.get(id=user_id)
            
            # Prevent deleting superusers or self
            if user.is_superuser or user == request.user:
                return JsonResponse({
                    'success': False, 
                    'message': 'Cannot delete superuser accounts or your own account.'
                })
            
            # Store user info for success message before deletion
            user_name = user.get_full_name() or user.username
            
            # Delete related objects first to avoid foreign key constraints
            # Delete club memberships
            from .models import ClubMember, MembershipRequest, EventRegistration, EventFeedback
            ClubMember.objects.filter(user=user).delete()
            MembershipRequest.objects.filter(user=user).delete()
            EventRegistration.objects.filter(user=user).delete()
            EventFeedback.objects.filter(user=user).delete()
            
            # Handle clubs created by this user - transfer ownership or delete
            from .models import Club, Event
            user_clubs = Club.objects.filter(created_by=user)
            for club in user_clubs:
                # If club has other leaders, transfer ownership to first leader
                if club.leader and club.leader.user != user:
                    club.created_by = club.leader.user
                    club.save()
                else:
                    # Delete club and its events if no other leaders
                    Event.objects.filter(club=club).delete()
                    club.delete()
            
            # Delete events created by this user
            Event.objects.filter(created_by=user).delete()
            
            # Delete club leader profile if exists
            if hasattr(user, 'clubleader'):
                user.clubleader.delete()
            
            # Delete user profile if exists
            if hasattr(user, 'userprofile'):
                user.userprofile.delete()
            
            # Finally delete the user
            user.delete()
            
            return JsonResponse({
                'success': True, 
                'message': f'🗑️ User "{user_name}" has been permanently deleted from the system.'
            })
            
        except User.DoesNotExist:
            return JsonResponse({
                'success': False, 
                'message': 'User not found.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False, 
                'message': f'An error occurred while deleting the user: {str(e)}'
            })


# ================================ PASSWORD RESET VIEWS ================================

from django.contrib.auth.views import PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView
from django.urls import reverse_lazy

class CustomPasswordResetView(PasswordResetView):
    template_name = 'registration/password_reset_form.html'
    email_template_name = 'registration/password_reset_email.html'
    subject_template_name = 'registration/password_reset_subject.txt'
    success_url = reverse_lazy('leads:password_reset_done')

class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'registration/password_reset_done.html'

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'registration/password_reset_confirm.html'
    success_url = reverse_lazy('leads:password_reset_complete')

class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'registration/password_reset_complete.html'


# ================================ SUPPORT TICKET SYSTEM ================================

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings

class SupportTicketCreateView(LoginRequiredMixin, generic.CreateView):
    """View for users to create support tickets"""
    model = SupportTicket
    template_name = 'leads/support_ticket_create.html'
    form_class = SupportTicketForm
    
    def form_valid(self, form):
        # Set the user who created the ticket
        form.instance.user = self.request.user
        form.instance.status = 'open'
        
        # Save the ticket
        ticket = form.save()
        
        # Send notification email to admins
        self._send_admin_notification(ticket)
        
        messages.success(
            self.request, 
            f'Support ticket #{ticket.id} has been created successfully. Our team will respond within 24 hours.'
        )
        
        return redirect('leads:support_ticket_success')
    
    def _send_admin_notification(self, ticket):
        """Send email notification to all supreme admins"""
        try:
            # Get all supreme admin emails
            admin_emails = User.objects.filter(
                is_activity_center_staff=True
            ).values_list('email', flat=True)
            
            admin_emails = [email for email in admin_emails if email]
            
            if admin_emails:
                send_mail(
                    subject=f'New Support Ticket #{ticket.id}: {ticket.subject}',
                    message=f"""
A new support ticket has been created:

Ticket ID: #{ticket.id}
User: {ticket.user.get_full_name() or ticket.user.username}
Email: {ticket.user.email}
Category: {ticket.get_category_display()}
Priority: {ticket.get_priority_display()}
Subject: {ticket.subject}

Description:
{ticket.description}

Please log in to the admin panel to respond to this ticket.
                    """.strip(),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=admin_emails,
                    fail_silently=True
                )
        except Exception:
            pass  # Don't break the process if email fails

class SupportTicketSuccessView(LoginRequiredMixin, generic.TemplateView):
    """Success page after creating a support ticket"""
    template_name = 'leads/support_ticket_success.html'

class SupportTicketListView(ActivityCenterStaffRequiredMixin, generic.ListView):
    """Admin view to see all support tickets"""
    template_name = 'leads/support_ticket_list.html'
    context_object_name = 'tickets'
    paginate_by = 20
    
    def get_queryset(self):
        from .models import SupportTicket
        
        # Get filter parameters
        status_filter = self.request.GET.get('status', 'all')
        search_query = self.request.GET.get('search', '')
        
        # Base queryset - all tickets ordered by creation date (newest first)
        queryset = SupportTicket.objects.all().select_related('user').order_by('-created_at')
        
        # Apply status filter
        if status_filter and status_filter != 'all':
            if status_filter in ['open', 'in_progress', 'resolved', 'closed']:
                queryset = queryset.filter(status=status_filter)
        
        # Apply search filter
        if search_query:
            queryset = queryset.filter(
                Q(subject__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(user__username__icontains=search_query) |
                Q(user__first_name__icontains=search_query) |
                Q(user__last_name__icontains=search_query) |
                Q(user__email__icontains=search_query)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from .models import SupportTicket
        
        # Calculate real-time statistics (fresh from database)
        all_tickets = SupportTicket.objects.all()
        
        # Get accurate counts for each status
        total_tickets = all_tickets.count()
        open_tickets = all_tickets.filter(status='open').count()
        in_progress_tickets = all_tickets.filter(status='in_progress').count()
        resolved_tickets = all_tickets.filter(status='resolved').count()
        closed_tickets = all_tickets.filter(status='closed').count()
        
        # Calculate additional metrics
        active_tickets = open_tickets + in_progress_tickets  # Tickets requiring attention
        completed_tickets = resolved_tickets + closed_tickets  # Tickets that are done
        
        # Recent activity (last 7 days)
        from datetime import timedelta
        week_ago = timezone.now() - timedelta(days=7)
        recent_tickets = all_tickets.filter(created_at__gte=week_ago).count()
        
        # Average response time (mock calculation - would need actual response tracking)
        avg_response_time = "< 24 hours"  # This would be calculated from actual response data
        
        context.update({
            # Core statistics
            'total_tickets': total_tickets,
            'open_tickets': open_tickets,
            'in_progress_tickets': in_progress_tickets,
            'resolved_tickets': resolved_tickets,
            'closed_tickets': closed_tickets,
            
            # Additional metrics
            'active_tickets': active_tickets,
            'completed_tickets': completed_tickets,
            'recent_tickets': recent_tickets,
            'avg_response_time': avg_response_time,
            
            # Filter context
            'current_status_filter': self.request.GET.get('status', 'all'),
            'search_query': self.request.GET.get('search', ''),
            
            # Completion rate
            'completion_rate': round((completed_tickets / total_tickets * 100) if total_tickets > 0 else 0, 1),
        })
        
        return context

class SupportTicketDetailView(ActivityCenterStaffRequiredMixin, generic.DetailView):
    """Admin view to see and respond to support tickets"""
    template_name = 'leads/support_ticket_detail.html'
    context_object_name = 'ticket'
    
    def get_queryset(self):
        from .models import SupportTicket
        return SupportTicket.objects.all()
    
    def post(self, request, pk):
        from .models import SupportTicket, SupportTicketResponse
        
        ticket = self.get_object()
        response_text = request.POST.get('response')
        new_status = request.POST.get('status')
        
        if response_text:
            # Create response
            SupportTicketResponse.objects.create(
                ticket=ticket,
                user=request.user,
                response=response_text
            )
            
            # Update ticket status if provided
            if new_status and new_status in ['open', 'in_progress', 'resolved', 'closed']:
                old_status = ticket.status
                ticket.status = new_status
                ticket.save()
                
                # Send email to user
                self._send_user_notification(ticket, response_text)
                
                # Success message with status change information
                if old_status != new_status:
                    messages.success(
                        request, 
                        f'✅ Response sent successfully and ticket status updated from "{old_status.replace("_", " ").title()}" to "{new_status.replace("_", " ").title()}".'
                    )
                else:
                    messages.success(request, '✅ Response sent successfully.')
            else:
                # Send email to user
                self._send_user_notification(ticket, response_text)
                messages.success(request, '✅ Response sent successfully.')
        elif new_status and new_status in ['open', 'in_progress', 'resolved', 'closed']:
            # Status update only (no response)
            old_status = ticket.status
            if old_status != new_status:
                ticket.status = new_status
                ticket.save()
                
                # Send status update notification to user
                self._send_status_update_notification(ticket, old_status, new_status)
                
                messages.success(
                    request, 
                    f'✅ Ticket status updated from "{old_status.replace("_", " ").title()}" to "{new_status.replace("_", " ").title()}".'
                )
            else:
                messages.info(request, 'ℹ️ Ticket status unchanged.')
        else:
            messages.error(request, '❌ Please provide a response or select a valid status.')
        
        return redirect('leads:support_ticket_detail', pk=pk)
    
    def _send_user_notification(self, ticket, response_text):
        """Send email notification to the user"""
        try:
            if ticket.user.email:
                send_mail(
                    subject=f'Response to Support Ticket #{ticket.id}',
                    message=f"""
Dear {ticket.user.get_full_name() or ticket.user.username},

We have responded to your support ticket:

Ticket ID: #{ticket.id}
Subject: {ticket.subject}
Status: {ticket.get_status_display()}

Response:
{response_text}

You can view your ticket status and full conversation at any time by logging into your account and visiting the Help Center.

If you need further assistance, please reply to this ticket or create a new one.

Best regards,
Support Team
                    """.strip(),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[ticket.user.email],
                    fail_silently=True
                )
        except Exception:
            pass  # Don't break the process if email fails
    
    def _send_status_update_notification(self, ticket, old_status, new_status):
        """Send status update notification to the user"""
        try:
            if ticket.user.email:
                status_messages = {
                    'open': 'Your ticket is now open and awaiting review.',
                    'in_progress': 'Your ticket is currently being worked on by our support team.',
                    'resolved': 'Your ticket has been resolved. Please review the solution provided.',
                    'closed': 'Your ticket has been closed. If you need further assistance, please create a new ticket.'
                }
                
                send_mail(
                    subject=f'Support Ticket #{ticket.id} Status Update',
                    message=f"""
Dear {ticket.user.get_full_name() or ticket.user.username},

Your support ticket status has been updated:

Ticket ID: #{ticket.id}
Subject: {ticket.subject}
Previous Status: {old_status.replace('_', ' ').title()}
New Status: {new_status.replace('_', ' ').title()}

{status_messages.get(new_status, 'Your ticket status has been updated.')}

You can view your ticket status and full conversation at any time by logging into your account and visiting the Help Center.

Best regards,
Support Team
                    """.strip(),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[ticket.user.email],
                    fail_silently=True
                )
        except Exception:
            pass  # Don't break the process if email fails


class MyTicketsView(LoginRequiredMixin, generic.ListView):
    """View for users to see their own support tickets"""
    template_name = 'leads/my_tickets.html'
    context_object_name = 'tickets'
    paginate_by = 10
    
    def get_queryset(self):
        from .models import SupportTicket
        return SupportTicket.objects.filter(
            user=self.request.user
        ).order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from .models import SupportTicket
        
        # Get user's ticket statistics
        user_tickets = SupportTicket.objects.filter(user=self.request.user)
        
        context.update({
            'total_tickets': user_tickets.count(),
            'open_tickets': user_tickets.filter(status='open').count(),
            'in_progress_tickets': user_tickets.filter(status='in_progress').count(),
            'resolved_tickets': user_tickets.filter(status='resolved').count(),
            'closed_tickets': user_tickets.filter(status='closed').count(),
        })
        
        return context


class MyTicketDetailView(LoginRequiredMixin, generic.DetailView):
    """View for users to see their own ticket details"""
    template_name = 'leads/my_ticket_detail.html'
    context_object_name = 'ticket'
    
    def get_queryset(self):
        from .models import SupportTicket
        # Users can only see their own tickets
        return SupportTicket.objects.filter(user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ticket = self.get_object()
        
        # Get all responses for this ticket
        responses = ticket.supportticketresponse_set.all().order_by('created_at')
        context['responses'] = responses
        
        return context

class SupremeAdminClubDeleteView(View):
    """Supreme Admin exclusive view to permanently delete clubs with cascading deletion"""
    
    def dispatch(self, request, *args, **kwargs):
        # Supreme admin authorization check
        if not (request.user.is_authenticated and (request.user.is_supreme_admin or request.user.is_superuser)):
            raise PermissionDenied("Only Supreme Administrators can delete clubs.")
        return super().dispatch(request, *args, **kwargs)
    
    def post(self, request, pk):
        try:
            club = get_object_or_404(Club, pk=pk)
            
            # Store club info for success message before deletion
            club_name = club.name
            member_count = club.clubmember_set.filter(status='approved').count()
            event_count = club.event_set.count()
            
            # Perform cascading deletion in proper order
            from .models import Event, ClubMember, MembershipRequest, EventRegistration, EventFeedback, ClubAnnouncement
            
            # 1. Delete all event-related data first
            club_events = Event.objects.filter(club=club)
            for event in club_events:
                # Delete event registrations and feedback
                EventRegistration.objects.filter(event=event).delete()
                EventFeedback.objects.filter(event=event).delete()
            
            # Delete all events
            club_events.delete()
            
            # 2. Delete all membership-related data
            ClubMember.objects.filter(club=club).delete()
            MembershipRequest.objects.filter(club=club).delete()
            
            # 3. Delete announcements
            ClubAnnouncement.objects.filter(club=club).delete()
            
            # 4. Handle club leader relationship
            if club.leader:
                # Clear the leader's club assignment but don't delete the leader
                club.leader.club = None
                club.leader.save()
            
            # 5. Finally delete the club itself
            club.delete()
            
            # Success response with detailed information
            return JsonResponse({
                'success': True,
                'message': f'Club "{club_name}" has been permanently deleted.',
                'details': {
                    'club_name': club_name,
                    'members_removed': member_count,
                    'events_deleted': event_count,
                    'deleted_by': request.user.get_full_name() or request.user.username,
                    'deletion_time': timezone.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            })
            
        except Club.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Club not found.'
            })
        except Exception as e:
            # Log the error for debugging
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error deleting club {pk}: {str(e)}")
            
            return JsonResponse({
                'success': False,
                'message': f'Error deleting club: {str(e)}'
            })
    
    def get(self, request, pk):
        """GET request not allowed - only POST for security"""
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method. Club deletion requires POST request.'
        })

class ClubMemberDetailModalView(ClubLeaderRequiredMixin, generic.DetailView):
    """AJAX view to get member details for modal popup"""
    model = ClubMember
    template_name = "leads/partials/member_detail_modal.html"
    context_object_name = 'member'
    
    def get_queryset(self):
        user = self.request.user
        # Get clubs this leader manages
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        # Return only members from clubs they have authority over
        return ClubMember.objects.filter(
            club__in=user_clubs,
            status='approved'
        ).select_related('user', 'club')


class ClubMemberMessageView(ClubLeaderRequiredMixin, generic.FormView):
    """View for club leaders to send messages to members"""
    template_name = "leads/member_message.html"
    form_class = MemberMessageForm
    
    def dispatch(self, request, *args, **kwargs):
        # Get the member and verify authority
        self.member = get_object_or_404(ClubMember, pk=kwargs['pk'])
        user = request.user
        
        # Verify this user has authority over this member's club
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        if not user_clubs.filter(id=self.member.club.id).exists():
            raise PermissionDenied("You don't have authority over this member.")
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['member'] = self.member
        context['club'] = self.member.club
        return context
    
    def form_valid(self, form):
        # Get form data
        subject = form.cleaned_data['subject']
        message_text = form.cleaned_data['message']
        is_urgent = form.cleaned_data.get('urgent', False)
        
        # Create MemberMessage object
        member_message = MemberMessage.objects.create(
            sender=self.request.user,
            recipient=self.member.user,
            club=self.member.club,
            member=self.member,
            subject=subject,
            message=message_text,
            message_type='club_message',
            is_urgent=is_urgent
        )
        
        # Send email notification
        urgency_marker = "[URGENT] " if is_urgent else ""
        email_subject = f"{urgency_marker}Message from {self.member.club.name} Leadership: {subject}"
        
        email_message = f"""
Dear {self.member.user.get_full_name() or self.member.user.username},

You have received a message from the leadership of {self.member.club.name}.

Subject: {subject}

Message:
{message_text}

---
This message was sent by: {self.request.user.get_full_name() or self.request.user.username}
Club: {self.member.club.name}
Date: {timezone.now().strftime('%B %d, %Y at %I:%M %p')}

You can view this message in your Message Center by logging into the student portal.
        """
        
        try:
            send_mail(
                subject=email_subject,
                message=email_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.member.user.email],
                fail_silently=False,
            )
            # Mark email as sent
            member_message.email_sent = True
            member_message.email_sent_at = timezone.now()
            member_message.save(update_fields=['email_sent', 'email_sent_at'])
            
            messages.success(
                self.request, 
                f"✅ Message sent successfully to {self.member.user.get_full_name() or self.member.user.username}! They will see it in their Message Center."
            )
        except Exception as e:
            messages.warning(
                self.request, 
                f"Message saved successfully but email notification failed. The member will still see the message in their Message Center."
            )
        
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('leads:club_members_only', kwargs={'club_id': self.member.club.id})


class ClubMemberRemoveView(ClubLeaderRequiredMixin, generic.FormView):
    """View for club leaders to remove members from clubs"""
    template_name = "leads/member_remove.html"
    form_class = MemberRemovalForm
    
    def dispatch(self, request, *args, **kwargs):
        # Get the member and verify authority
        self.member = get_object_or_404(ClubMember, pk=kwargs['pk'])
        user = request.user
        
        # Verify this user has authority over this member's club
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        if not user_clubs.filter(id=self.member.club.id).exists():
            raise PermissionDenied("You don't have authority over this member.")
        
        # Prevent self-removal
        if self.member.user == request.user:
            messages.error(request, "You cannot remove yourself from the club.")
            return redirect('leads:club_members_only', club_id=self.member.club.id)
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['member'] = self.member
        context['club'] = self.member.club
        return context
    
    def form_valid(self, form):
        reason = form.cleaned_data['reason']
        notify_member = form.cleaned_data.get('notify_member', True)
        
        # Send notification email if requested
        if notify_member:
            email_subject = f"Club Membership Update: {self.member.club.name}"
            email_message = f"""
Dear {self.member.user.get_full_name() or self.member.user.username},

We regret to inform you that your membership with {self.member.club.name} has been discontinued.

Reason provided by club leadership:
{reason}

If you have any questions or concerns about this decision, please contact the club leadership directly at {self.member.club.contact_email}.

You are welcome to apply for membership again in the future if you wish.

---
{self.member.club.name} Leadership Team
Date: {timezone.now().strftime('%B %d, %Y at %I:%M %p')}
            """
            
            try:
                send_mail(
                    subject=email_subject,
                    message=email_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[self.member.user.email],
                    fail_silently=False,
                )
            except Exception as e:
                messages.warning(
                    self.request, 
                    "Member removed but email notification failed. Please contact the member directly if needed."
                )
        
        # Remove the member
        member_name = self.member.user.get_full_name() or self.member.user.username
        club_name = self.member.club.name
        
        self.member.delete()
        
        messages.success(
            self.request, 
            f"✅ {member_name} has been removed from {club_name}."
        )
        
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('leads:club_members_only', kwargs={'club_id': self.member.club.id})


class MessageCenterView(LoginRequiredMixin, generic.ListView):
    """Student message center to view messages from club leaders"""
    model = MemberMessage
    template_name = "leads/message_center.html"
    context_object_name = 'messages'
    paginate_by = 20
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow students (non-organizers) to access this view
        if request.user.is_activity_center_staff or request.user.is_club_leader:
            messages.error(request, "Access denied. This area is for club members only.")
            return redirect('leads:admin_dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        # Get messages for the current user, ordered by newest first
        queryset = MemberMessage.objects.filter(
            recipient=self.request.user
        ).select_related('sender', 'club', 'member').order_by('-created_at')
        
        # Filter by status if specified
        status_filter = self.request.GET.get('status')
        if status_filter in ['unread', 'read', 'archived']:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by club if specified
        club_filter = self.request.GET.get('club')
        if club_filter:
            try:
                club_id = int(club_filter)
                queryset = queryset.filter(club_id=club_id)
            except (ValueError, TypeError):
                pass
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get message counts by status
        all_messages = MemberMessage.objects.filter(recipient=user)
        context['unread_count'] = all_messages.filter(status='unread').count()
        context['read_count'] = all_messages.filter(status='read').count()
        context['archived_count'] = all_messages.filter(status='archived').count()
        context['total_messages'] = all_messages.count()
        
        # Get clubs for filtering
        user_clubs = Club.objects.filter(
            clubmember__user=user,
            clubmember__status='approved'
        ).distinct()
        context['user_clubs'] = user_clubs
        
        # Current filters
        context['current_status'] = self.request.GET.get('status', 'all')
        context['current_club'] = self.request.GET.get('club', 'all')
        
        return context


class MessageDetailView(LoginRequiredMixin, generic.DetailView):
    """Student view to see individual message details"""
    model = MemberMessage
    template_name = "leads/message_detail.html"
    context_object_name = 'message'
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow students (non-organizers) to access this view
        if request.user.is_activity_center_staff or request.user.is_club_leader:
            messages.error(request, "Access denied. This area is for club members only.")
            return redirect('leads:admin_dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        # Only allow users to see their own messages
        return MemberMessage.objects.filter(recipient=self.request.user)
    
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # Mark message as read when viewed
        if obj.status == 'unread':
            obj.mark_as_read()
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get previous and next messages for navigation
        current_message = self.object
        user_messages = MemberMessage.objects.filter(
            recipient=self.request.user
        ).order_by('-created_at')
        
        try:
            current_index = list(user_messages.values_list('id', flat=True)).index(current_message.id)
            if current_index > 0:
                context['previous_message'] = user_messages[current_index - 1]
            if current_index < len(user_messages) - 1:
                context['next_message'] = user_messages[current_index + 1]
        except (ValueError, IndexError):
            pass
        
        return context


class MessageActionView(LoginRequiredMixin, View):
    """AJAX view to handle message actions (mark as read, archive, etc.)"""
    
    def post(self, request):
        message_id = request.POST.get('message_id')
        action = request.POST.get('action')
        
        try:
            message = MemberMessage.objects.get(
                id=message_id,
                recipient=request.user
            )
            
            if action == 'mark_read':
                message.mark_as_read()
                return JsonResponse({
                    'success': True,
                    'message': 'Message marked as read'
                })
            elif action == 'mark_unread':
                message.status = 'unread'
                message.read_at = None
                message.save(update_fields=['status', 'read_at'])
                return JsonResponse({
                    'success': True,
                    'message': 'Message marked as unread'
                })
            elif action == 'archive':
                message.mark_as_archived()
                return JsonResponse({
                    'success': True,
                    'message': 'Message archived'
                })
            elif action == 'unarchive':
                message.status = 'read'
                message.save(update_fields=['status'])
                return JsonResponse({
                    'success': True,
                    'message': 'Message unarchived'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid action'
                })
                
        except MemberMessage.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Message not found'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })


class ClubLeaderConversationHistoryView(ClubLeaderRequiredMixin, generic.ListView):
    """View for club leaders to see their conversation history with a specific member"""
    model = MemberMessage
    template_name = "leads/conversation_history.html"
    context_object_name = 'messages'
    paginate_by = 50
    
    def dispatch(self, request, *args, **kwargs):
        # Get the member and verify authority
        member_id = self.kwargs.get('member_id')
        try:
            self.member = ClubMember.objects.get(id=member_id)
        except ClubMember.DoesNotExist:
            messages.error(request, "Member not found.")
            return redirect('leads:club_leader_dashboard')
        
        # Verify this user has authority over this club
        user = request.user
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        if not user_clubs.filter(id=self.member.club.id).exists():
            messages.error(request, "You don't have authority over this club.")
            return redirect('leads:club_leader_dashboard')
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        # Get all messages between this leader and the member
        return MemberMessage.objects.filter(
            Q(sender=self.request.user, recipient=self.member.user) |
            Q(sender=self.member.user, recipient=self.request.user),
            club=self.member.club
        ).select_related('sender', 'recipient', 'club').order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['member'] = self.member
        context['club'] = self.member.club
        
        # Get conversation stats
        total_messages = self.get_queryset().count()
        sent_by_leader = self.get_queryset().filter(sender=self.request.user).count()
        sent_by_member = self.get_queryset().filter(sender=self.member.user).count()
        
        context.update({
            'total_messages': total_messages,
            'sent_by_leader': sent_by_leader,
            'sent_by_member': sent_by_member,
        })
        
        return context


class ClubLeaderMessageCenterView(ClubLeaderRequiredMixin, generic.ListView):
    """Message center for club leaders to see all conversations with their members"""
    model = MemberMessage
    template_name = "leads/leader_message_center.html"
    context_object_name = 'conversations'
    paginate_by = 20
    
    def get_queryset(self):
        user = self.request.user
        
        # Get clubs this leader manages
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        # Get all messages from these clubs
        messages_queryset = MemberMessage.objects.filter(
            club__in=user_clubs
        ).select_related('sender', 'recipient', 'club', 'member')
        
        # Group conversations by member
        conversations = {}
        for message in messages_queryset.order_by('-created_at'):
            # Create a unique key for each member conversation
            if message.sender == user:
                # Message sent by leader to member
                member_key = f"{message.club.id}_{message.recipient.id}"
                member_user = message.recipient
                try:
                    member_obj = ClubMember.objects.get(club=message.club, user=message.recipient)
                except ClubMember.DoesNotExist:
                    continue
            else:
                # Message sent by member to leader
                member_key = f"{message.club.id}_{message.sender.id}"
                member_user = message.sender
                try:
                    member_obj = ClubMember.objects.get(club=message.club, user=message.sender)
                except ClubMember.DoesNotExist:
                    continue
            
            if member_key not in conversations:
                conversations[member_key] = {
                    'member': member_obj,
                    'club': message.club,
                    'last_message': message,
                    'total_messages': 0,
                    'unread_from_member': 0,
                    'last_activity': message.created_at
                }
            
            # Update conversation info
            conv = conversations[member_key]
            conv['total_messages'] += 1
            
            # Count unread messages from member to leader
            if message.sender != user and message.status == 'unread':
                conv['unread_from_member'] += 1
            
            # Update last activity if this message is newer
            if message.created_at > conv['last_activity']:
                conv['last_message'] = message
                conv['last_activity'] = message.created_at
        
        # Convert to list and sort by last activity
        conversations_list = list(conversations.values())
        conversations_list.sort(key=lambda x: x['last_activity'], reverse=True)
        
        return conversations_list
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get clubs this leader manages
        if hasattr(user, 'clubleader'):
            managed_clubs = Club.objects.filter(leader=user.clubleader)
        else:
            managed_clubs = Club.objects.none()
        
        created_clubs = Club.objects.filter(created_by=user)
        user_clubs = (managed_clubs | created_clubs).distinct()
        
        # Get overall stats
        total_conversations = len(self.get_queryset())
        total_messages_sent = MemberMessage.objects.filter(
            sender=user,
            club__in=user_clubs
        ).count()
        
        total_messages_received = MemberMessage.objects.filter(
            recipient=user,
            club__in=user_clubs
        ).count()
        
        unread_messages = MemberMessage.objects.filter(
            recipient=user,
            club__in=user_clubs,
            status='unread'
        ).count()
        
        context.update({
            'user_clubs': user_clubs,
            'total_conversations': total_conversations,
            'total_messages_sent': total_messages_sent,
            'total_messages_received': total_messages_received,
            'unread_messages': unread_messages,
        })
        
        return context

class MemberReplyView(LoginRequiredMixin, generic.FormView):
    """View for club members to reply to messages from club leaders"""
    template_name = "leads/member_reply.html"
    form_class = MemberReplyForm
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow students (non-organizers) to access this view
        if request.user.is_activity_center_staff or request.user.is_club_leader:
            messages.error(request, "Access denied. Only club members can reply to messages.")
            return redirect('leads:admin_dashboard')
        
        # Get the original message and verify the user can reply to it
        message_id = self.kwargs.get('message_id')
        try:
            self.original_message = MemberMessage.objects.get(
                id=message_id,
                recipient=request.user
            )
        except MemberMessage.DoesNotExist:
            messages.error(request, "Message not found or you don't have permission to reply to it.")
            return redirect('leads:message_center')
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['original_message'] = self.original_message
        context['club'] = self.original_message.club
        context['leader'] = self.original_message.sender
        return context
    
    def form_valid(self, form):
        # Get form data
        reply_message = form.cleaned_data['message']
        is_urgent = form.cleaned_data['urgent']
        
        # Get the club member object for this user
        try:
            member = ClubMember.objects.get(
                user=self.request.user,
                club=self.original_message.club
            )
        except ClubMember.DoesNotExist:
            messages.error(self.request, "You are not a member of this club.")
            return redirect('leads:message_center')
        
        # Create the reply message
        reply = MemberMessage.objects.create(
            sender=self.request.user,
            recipient=self.original_message.sender,
            club=self.original_message.club,
            member=member,
            subject=f"Re: {self.original_message.subject}",
            message=reply_message,
            message_type='reply',
            is_urgent=is_urgent,
            status='unread'
        )
        
        # Send email notification to the club leader
        try:
            email_subject = f"New Reply from {self.request.user.get_full_name() or self.request.user.username} - {self.original_message.club.name}"
            email_message = f"""
Dear {self.original_message.sender.get_full_name() or self.original_message.sender.username},

You have received a new reply from a club member.

From: {self.request.user.get_full_name() or self.request.user.username}
Club: {self.original_message.club.name}
Subject: Re: {self.original_message.subject}
{'🚨 URGENT MESSAGE' if is_urgent else ''}

Message:
{reply_message}

---
You can view and manage all your club messages by logging into the Club Management System.

This is an automated message from the EMU Club Management System.
            """
            
            send_mail(
                subject=email_subject,
                message=email_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.original_message.sender.email],
                fail_silently=False,
            )
            
            # Update the reply to mark email as sent
            reply.email_sent = True
            reply.email_sent_at = timezone.now()
            reply.save(update_fields=['email_sent', 'email_sent_at'])
            
        except Exception as e:
            # Reply was created but email failed
            messages.warning(
                self.request, 
                "Your reply was sent but email notification failed. The club leader will still see your message in the system."
            )
        
        messages.success(
            self.request, 
            f"✅ Your reply has been sent to {self.original_message.sender.get_full_name() or self.original_message.sender.username}!"
        )
        
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('leads:message_detail', kwargs={'pk': self.original_message.id})


class SupremeAdminEventDeleteView(SupremeAdminRequiredMixin, generic.DeleteView):
    """Supreme Admin can delete any event"""
    model = Event
    template_name = "leads/event_delete_confirm.html"
    context_object_name = "event"
    
    def get_queryset(self):
        # Supreme Admin can delete events from any organization
        return Event.objects.all()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event = self.get_object()
        
        # Get related data for context
        context.update({
            'registration_count': event.eventregistration_set.count(),
            'has_registrations': event.eventregistration_set.exists(),
            'club': event.club,
            'is_past_event': event.date_time < timezone.now() if event.date_time else False,
        })
        return context
    
    def delete(self, request, *args, **kwargs):
        event = self.get_object()
        event_title = event.title
        club_name = event.club.name
        
        try:
            # Send cancellation notifications to registered users
            if event.eventregistration_set.exists():
                for registration in event.eventregistration_set.all():
                    try:
                        send_mail(
                            subject=f"Event Deleted: {event_title}",
                            message=f"""
Dear {registration.user.get_full_name() or registration.user.username},

The event "{event_title}" organized by {club_name} has been deleted by the system administrator.

Event Details:
- Date: {event.date_time.strftime('%B %d, %Y at %I:%M %p') if event.date_time else 'N/A'}
- Location: {event.location}

We apologize for any inconvenience caused.

Best regards,
EMU Club Management System
                            """,
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            recipient_list=[registration.user.email],
                            fail_silently=True,
                        )
                    except Exception:
                        continue
            
            # Log the deletion
            messages.success(
                request, 
                f'✅ Event "{event_title}" has been permanently deleted. '
                f'Notifications sent to {event.eventregistration_set.count()} registered users.'
            )
            
        except Exception as e:
            messages.warning(
                request,
                f'Event deleted but some notifications may have failed to send.'
            )
        
        return super().delete(request, *args, **kwargs)
    
    def get_success_url(self):
        return reverse('leads:event_calendar')


class MemberConversationHistoryView(LoginRequiredMixin, generic.View):
    """Chat interface for club members to view conversation history and send replies"""
    template_name = "leads/member_conversation_history.html"
    
    def dispatch(self, request, *args, **kwargs):
        # Only allow students (non-organizers) to access this view
        if request.user.is_activity_center_staff or request.user.is_club_leader:
            messages.error(request, "Access denied. Only club members can view conversation history.")
            return redirect('leads:admin_dashboard')
        
        # Get the club ID and verify member access
        club_id = self.kwargs.get('club_id')
        try:
            self.club = Club.objects.get(id=club_id)
            # Verify this user is a member of this club
            self.member = ClubMember.objects.get(
                user=request.user,
                club=self.club,
                status='approved'
            )
        except (Club.DoesNotExist, ClubMember.DoesNotExist):
            messages.error(request, "Club not found or you are not a member of this club.")
            return redirect('leads:message_center')
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_messages(self):
        # Get all messages in this club where user is either sender or recipient
        return MemberMessage.objects.filter(
            club=self.club,
            member=self.member
        ).select_related('sender', 'recipient', 'club').order_by('created_at')  # Chronological order for chat
    
    def get_leaders(self, messages_queryset):
        # Get the club leader(s) this member has conversations with
        leader_users = messages_queryset.exclude(
            sender=self.request.user
        ).values_list('sender', flat=True).distinct()
        
        leaders = []
        for leader_user_id in leader_users:
            try:
                leader_user = User.objects.get(id=leader_user_id)
                leaders.append(leader_user)
            except User.DoesNotExist:
                continue
        return leaders
    
    def get(self, request, *args, **kwargs):
        messages_queryset = self.get_messages()
        leaders = self.get_leaders(messages_queryset)
        
        # Mark all unread messages as read when user opens chat
        unread_messages = messages_queryset.filter(
            recipient=request.user,
            status='unread'
        )
        for msg in unread_messages:
            msg.status = 'read'
            msg.read_at = timezone.now()
        if unread_messages.exists():
            MemberMessage.objects.bulk_update(unread_messages, ['status', 'read_at'])
        
        context = {
            'club': self.club,
            'member': self.member,
            'messages': messages_queryset,
            'leaders': leaders,
            'form': MemberReplyForm(),
            'total_messages': messages_queryset.count(),
            'sent_by_member': messages_queryset.filter(sender=request.user).count(),
            'received_by_member': messages_queryset.filter(recipient=request.user).count(),
        }
        
        return render(request, self.template_name, context)
    
    def post(self, request, *args, **kwargs):
        form = MemberReplyForm(request.POST)
        
        if form.is_valid():
            # Get form data
            reply_message = form.cleaned_data['message']
            is_urgent = form.cleaned_data['urgent']
            
            # Get the most recent conversation partner (club leader)
            messages_queryset = self.get_messages()
            recent_leader_message = messages_queryset.filter(
                sender__is_club_leader=True
            ).last()
            
            if not recent_leader_message:
                messages.error(request, "No previous conversation found to reply to.")
                return redirect('leads:member_conversation_history', club_id=self.club.id)
            
            recipient = recent_leader_message.sender
            
            # Create the reply message
            reply = MemberMessage.objects.create(
                sender=request.user,
                recipient=recipient,
                club=self.club,
                member=self.member,
                subject=f"Re: Conversation with {self.club.name}",
                message=reply_message,
                message_type='reply',
                is_urgent=is_urgent,
                status='unread'
            )
            
            # Send email notification to the club leader
            try:
                email_subject = f"New Reply from {request.user.get_full_name() or request.user.username} - {self.club.name}"
                email_message = f"""
Dear {recipient.get_full_name() or recipient.username},

You have received a new reply from a club member in the chat.

From: {request.user.get_full_name() or request.user.username}
Club: {self.club.name}
{'🚨 URGENT MESSAGE' if is_urgent else ''}

Message:
{reply_message}

---
You can view and respond to this message by logging into the Club Management System.

This is an automated message from the EMU Club Management System.
                """
                
                send_mail(
                    subject=email_subject,
                    message=email_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[recipient.email],
                    fail_silently=False,
                )
                
                # Update the reply to mark email as sent
                reply.email_sent = True
                reply.email_sent_at = timezone.now()
                reply.save(update_fields=['email_sent', 'email_sent_at'])
                
            except Exception as e:
                # Reply was created but email failed
                messages.warning(
                    request, 
                    "Your message was sent but email notification failed. The club leader will still see your message in the system."
                )
            
            messages.success(request, f"✅ Message sent successfully!")
            return redirect('leads:member_conversation_history', club_id=self.club.id)
        
        # If form is invalid, reload page with errors
        messages_queryset = self.get_messages()
        leaders = self.get_leaders(messages_queryset)
        
        context = {
            'club': self.club,
            'member': self.member,
            'messages': messages_queryset,
            'leaders': leaders,
            'form': form,
            'total_messages': messages_queryset.count(),
            'sent_by_member': messages_queryset.filter(sender=request.user).count(),
            'received_by_member': messages_queryset.filter(recipient=request.user).count(),
        }
        
        return render(request, self.template_name, context)
