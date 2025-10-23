from django import forms 
from .models import Label,User,Agent,Category,ClubLeader,ClubMember,Club,Event,EventRegistration,EventFeedback,MembershipRequest,ClubAnnouncement,SupportTicket,SupportTicketResponse
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm,UsernameField
from django.utils import timezone

User=get_user_model()

class LeadModelForm(forms.ModelForm):
    class Meta:
        model = Label
        fields=(
            'first_name',
            'last_name',
            'age',
            'phone_number',
            'source',
            'profile_picture',
            'special_files',
            'category',
            'agent',
            "description",
            "email"
        )

class LeadForm(forms.Form):
    
    SOURCE_CHOICE=(
        ('YouTube','YOUTUBE'),('Google','GOOGLE'),('NewsLetter','NEWSLETTER')
    )
    
    first_name=forms.CharField(max_length=30)
    last_name=forms.CharField(max_length=30)
    age=forms.IntegerField(min_value=0)
    phone_number=forms.BooleanField()
    source=forms.ChoiceField(choices=SOURCE_CHOICE,required=False)
    profile_picture=forms.ImageField(required=False)
    special_files=forms.FileField(required=False)

class UniqueUserCreationFrom(UserCreationForm):
    class Meta:
        model=User
        fields=(
            "username",
        )
        field_classes={'username':UsernameField}

class AgentCreationForm(forms.Form):
    agent = forms.ModelChoiceField(queryset=Agent.objects.none())
    
    def __init__(self,*args,**kwargs):
        request=kwargs.pop("request")
        agents=Agent.objects.filter(organization=request.user.userprofile)
        super(AgentCreationForm,self).__init__(*args,**kwargs)
        self.fields["agent"].queryset=agents

class CategoryModelForm(forms.ModelForm):
    class Meta:
        model=Category
        fields=(
            "name",
        )

class ClubLeaderModelForm(forms.ModelForm):
    class Meta:
        model = ClubLeader
        fields = (
            'user',
            'club',
        )

class ClubLeaderCreationForm(forms.Form):
    email = forms.EmailField()
    username = forms.CharField(max_length=100)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    club = forms.ModelChoiceField(queryset=Club.objects.none(), required=False, help_text="Optional: Assign to a specific club")
    
    def __init__(self, *args, **kwargs):
        request = kwargs.pop("request")
        # Supreme Admin can see ALL clubs (including pending ones)
        clubs = Club.objects.filter(organization=request.user.userprofile).order_by('status', 'name')
        super(ClubLeaderCreationForm, self).__init__(*args, **kwargs)
        self.fields["club"].queryset = clubs
        
        # Add CSS classes for styling
        for field_name, field in self.fields.items():
            if field_name == 'club':
                field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-transparent'
            else:
                field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-transparent'

class ClubMemberModelForm(forms.ModelForm):
    class Meta:
        model = ClubMember
        fields = (
            'user',
            'club_leader',
            'club',
        )

class ClubMemberCreationForm(forms.Form):
    email = forms.EmailField()
    username = forms.CharField(max_length=100)
    club_leader = forms.ModelChoiceField(queryset=ClubLeader.objects.none(), required=False)
    club = forms.ModelChoiceField(queryset=Club.objects.none(), required=False)
    
    def __init__(self, *args, **kwargs):
        request = kwargs.pop("request")
        club_leaders = ClubLeader.objects.filter(organization=request.user.userprofile)
        clubs = Club.objects.filter(organization=request.user.userprofile, status='approved')
        super(ClubMemberCreationForm, self).__init__(*args, **kwargs)
        self.fields["club_leader"].queryset = club_leaders
        self.fields["club"].queryset = clubs
        
class AssignClubLeaderForm(forms.Form):
    club_leader = forms.ModelChoiceField(queryset=ClubLeader.objects.none())
    
    def __init__(self, *args, **kwargs):
        request = kwargs.pop("request")
        club_leaders = ClubLeader.objects.filter(organization=request.user.userprofile)
        super(AssignClubLeaderForm, self).__init__(*args, **kwargs)
        self.fields["club_leader"].queryset = club_leaders

class AssignLeaderToClubForm(forms.Form):
    leader = forms.ModelChoiceField(
        queryset=ClubLeader.objects.none(),
        empty_label="Select a leader...",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        request = kwargs.pop("request")
        super(AssignLeaderToClubForm, self).__init__(*args, **kwargs)
        # Only show leaders who don't already have a club assigned
        available_leaders = ClubLeader.objects.filter(
            organization=request.user.userprofile,
            club__isnull=True  # Leaders without clubs
        )
        self.fields["leader"].queryset = available_leaders

# Club Forms
class ClubModelForm(forms.ModelForm):
    class Meta:
        model = Club
        fields = (
            'name',
            'description',
            'mission_statement',
            'goals',
            'contact_email',
            'contact_phone',
            'logo',
            'banner_image',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'mission_statement': forms.Textarea(attrs={'rows': 3}),
            'goals': forms.Textarea(attrs={'rows': 3}),
        }

class ClubCreationForm(forms.ModelForm):
    class Meta:
        model = Club
        fields = (
            'name',
            'description',
            'mission_statement',
            'goals',
            'contact_email',
            'contact_phone',
            'logo',
            'banner_image',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'mission_statement': forms.Textarea(attrs={'rows': 3}),
            'goals': forms.Textarea(attrs={'rows': 3}),
        }

class ClubApprovalForm(forms.ModelForm):
    class Meta:
        model = Club
        fields = ('status',)
        widgets = {
            'status': forms.Select(choices=[
                ('approved', 'Approve'),
                ('rejected', 'Reject'),
                ('suspended', 'Suspend'),
            ])
        }

# Event Forms
class EventModelForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = (
            'title',
            'description',
            'club',
            'date_time',
            'end_time',
            'location',
            'capacity',
            'registration_deadline',
            'event_image',
            'is_public',
            'requires_registration',
        )
        widgets = {
            'date_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'registration_deadline': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }
    
    def __init__(self, *args, **kwargs):
        request = kwargs.pop("request", None)
        super(EventModelForm, self).__init__(*args, **kwargs)
        if request:
            if request.user.is_activity_center_staff:
                self.fields["club"].queryset = Club.objects.filter(
                    organization=request.user.userprofile, 
                    status='approved'
                )
            elif request.user.is_club_leader:
                self.fields["club"].queryset = Club.objects.filter(
                    clubleader__user=request.user,
                    status='approved'
                )

class EventCreationForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = (
            'title',
            'description',
            'date_time',
            'end_time',
            'location',
            'capacity',
            'registration_deadline',
            'event_image',
            'is_public',
            'requires_registration',
        )
        widgets = {
            'date_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'registration_deadline': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class EventApprovalForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ('status',)
        widgets = {
            'status': forms.Select(choices=[
                ('approved', 'Approve'),
                ('rejected', 'Reject'),
            ])
        }

class EventRegistrationForm(forms.ModelForm):
    class Meta:
        model = EventRegistration
        fields = ('notes',)
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Any special requirements or notes (optional)'}),
        }

class EventFeedbackForm(forms.ModelForm):
    class Meta:
        model = EventFeedback
        fields = (
            'rating',
            'feedback_text',
            'is_anonymous',
        )
        widgets = {
            'feedback_text': forms.Textarea(attrs={'rows': 4}),
            'rating': forms.Select(),
        }

class MembershipRequestForm(forms.ModelForm):
    class Meta:
        model = MembershipRequest
        fields = ('message',)
        widgets = {
            'message': forms.Textarea(attrs={
                'rows': 3, 
                'placeholder': 'Why would you like to join this club? (optional)'
            }),
        }

class MembershipRequestProcessForm(forms.ModelForm):
    class Meta:
        model = MembershipRequest
        fields = ('status',)
        widgets = {
            'status': forms.Select(choices=[
                ('approved', 'Approve'),
                ('rejected', 'Reject'),
            ])
        }

class ClubAnnouncementForm(forms.ModelForm):
    class Meta:
        model = ClubAnnouncement
        fields = (
            'title',
            'content',
            'is_urgent',
            'target_audience',
        )
        widgets = {
            'content': forms.Textarea(attrs={'rows': 5}),
        }
    
    def __init__(self, *args, **kwargs):
        request = kwargs.pop("request", None)
        super(ClubAnnouncementForm, self).__init__(*args, **kwargs)
        if request and request.user.is_club_leader:
            # Club leaders can only target all members or members only
            self.fields['target_audience'].choices = [
                ('all', 'All Members'),
                ('members', 'Members Only'),
            ]

class EventSearchForm(forms.Form):
    search = forms.CharField(max_length=200, required=False, widget=forms.TextInput(attrs={
        'placeholder': 'Search events...',
        'class': 'form-control'
    }))
    club = forms.ModelChoiceField(queryset=Club.objects.none(), required=False, empty_label="All Clubs")
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    
    def __init__(self, *args, **kwargs):
        super(EventSearchForm, self).__init__(*args, **kwargs)
        self.fields["club"].queryset = Club.objects.filter(status='approved')

class ClubSearchForm(forms.Form):
    search = forms.CharField(max_length=200, required=False, widget=forms.TextInput(attrs={
        'placeholder': 'Search clubs...',
        'class': 'form-control'
    }))
    
class AttendanceForm(forms.Form):
    registrations = forms.ModelMultipleChoiceField(
        queryset=EventRegistration.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )
    
    def __init__(self, *args, **kwargs):
        event = kwargs.pop('event', None)
        super(AttendanceForm, self).__init__(*args, **kwargs)
        if event:
            self.fields['registrations'].queryset = EventRegistration.objects.filter(
                event=event, 
                status='registered'
            )

class StudentSignupForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    student_id = forms.CharField(max_length=20, required=False, help_text="Optional student ID")
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'student_id', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super(StudentSignupForm, self).__init__(*args, **kwargs)
        # Add CSS classes for styling
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent'
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        # Set student permissions
        user.is_activity_center_staff = False
        user.is_agent = False
        user.is_club_leader = False
        user.is_club_member = True
        
        if commit:
            user.save()
        return user

class PromoteMemberToLeaderForm(forms.Form):
    club = forms.ModelChoiceField(
        queryset=Club.objects.none(),
        empty_label="Select a club to lead...",
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text="Select which club this member will lead"
    )
    
    def __init__(self, *args, **kwargs):
        request = kwargs.pop("request")
        super(PromoteMemberToLeaderForm, self).__init__(*args, **kwargs)
        # Show all approved clubs in the organization
        available_clubs = Club.objects.filter(
            organization=request.user.userprofile,
            status='approved'
        )
        self.fields["club"].queryset = available_clubs

class ActivityCenterStaffSignupForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    staff_id = forms.CharField(max_length=20, required=False, help_text="Optional staff ID")
    department = forms.CharField(max_length=100, required=False, help_text="Department/Office")
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'staff_id', 'department', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super(ActivityCenterStaffSignupForm, self).__init__(*args, **kwargs)
        # Add CSS classes for styling
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent'
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        # Set Activity Center Staff permissions
        user.is_activity_center_staff = False  # Legacy field
        user.is_agent = False
        user.is_club_leader = False
        user.is_club_member = False
        user.is_activity_center_staff = True
        
        if commit:
            user.save()
        return user

class ClubLeaderSignupForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    student_id = forms.CharField(max_length=20, required=False, help_text="Optional student ID")
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'student_id', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super(ClubLeaderSignupForm, self).__init__(*args, **kwargs)
        # Add CSS classes for styling
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent'
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        # Set Club Leader permissions
        user.is_activity_center_staff = False  # Legacy field
        user.is_agent = False
        user.is_club_leader = True
        user.is_club_member = False
        user.is_activity_center_staff = False
        
        if commit:
            user.save()
        return user


# ================================ SUPPORT TICKET FORMS ================================

class SupportTicketForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ('subject', 'category', 'priority', 'description')
        widgets = {
            'subject': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'placeholder': 'Brief description of your issue'
            }),
            'category': forms.Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500'
            }),
            'priority': forms.Select(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'rows': 6,
                'placeholder': 'Please provide detailed information about your issue, including any error messages or steps to reproduce the problem.'
            })
        }

class SupportTicketResponseForm(forms.ModelForm):
    class Meta:
        model = SupportTicketResponse
        fields = ('response',)
        widgets = {
            'response': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Enter your response here...',
                'class': 'w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent'
            })
        }

# New forms for member management functionality
class MemberMessageForm(forms.Form):
    """Form for club leaders to send messages to club members"""
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500',
            'placeholder': 'Enter message subject...'
        })
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 5,
            'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500',
            'placeholder': 'Enter your message...'
        })
    )
    urgent = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'rounded border-gray-300 text-indigo-600 focus:ring-indigo-500'
        }),
        label='Mark as urgent'
    )

class MemberRemovalForm(forms.Form):
    """Form for club leaders to remove members with reason"""
    reason = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 3,
            'class': 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500',
            'placeholder': 'Please provide a reason for removing this member...'
        }),
        help_text='This reason will be included in the notification email to the member.'
    )
    notify_member = forms.BooleanField(
        initial=True,
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'rounded border-gray-300 text-red-600 focus:ring-red-500'
        }),
        label='Send notification email to member'
    )

class MemberReplyForm(forms.Form):
    """Form for club members to reply to messages from club leaders"""
    message = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 6,
            'class': 'w-full px-4 py-3 border-2 border-gray-300 rounded-xl focus:outline-none focus:ring-3 focus:ring-green-500 focus:border-green-500 resize-vertical text-gray-900 placeholder-gray-500 transition-all duration-200',
            'placeholder': 'Write your reply here... \n\nPress Ctrl+Enter to send quickly',
            'style': 'min-height: 120px; max-height: 300px;'
        }),
        label='Your Message',
        help_text='Be clear and specific in your response. Your message will be sent via email notification.',
        max_length=2000,
        required=True
    )
    urgent = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'w-4 h-4 text-red-600 bg-gray-100 border-gray-300 rounded focus:ring-red-500 dark:focus:ring-red-600 dark:ring-offset-gray-800 focus:ring-2 dark:bg-gray-700 dark:border-gray-600'
        }),
        label='Mark as urgent',
        help_text='Check this box if your message requires immediate attention'
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add custom validation and enhanced styling
        self.fields['message'].widget.attrs.update({
            'data-min-length': '10',
            'data-max-length': '2000'
        })
    
    def clean_message(self):
        message = self.cleaned_data.get('message', '').strip()
        if len(message) < 10:
            raise forms.ValidationError('Please write a more detailed message (at least 10 characters).')
        if len(message) > 2000:
            raise forms.ValidationError('Your message is too long. Please keep it under 2000 characters.')
        return message