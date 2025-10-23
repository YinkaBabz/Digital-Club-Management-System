from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone


class User(AbstractUser):
    is_agent = models.BooleanField(default=False)
    is_club_leader = models.BooleanField(default=False)  # Club Leaders/Moderators
    is_club_member = models.BooleanField(default=False)  # Students
    is_activity_center_staff = models.BooleanField(default=False)  # Activity Center Staff (System Administrators)
    is_supreme_admin = models.BooleanField(default=False)  # Supreme Administrator with exclusive approval rights

class UserProfile(models.Model):
    user = models.OneToOneField("User", on_delete=models.CASCADE)
    
    def __str__(self):
        return self.user.username

class Club(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('suspended', 'Suspended'),
    )
    
    name = models.CharField(max_length=200)
    description = models.TextField()
    mission_statement = models.TextField(blank=True, null=True)
    goals = models.TextField(blank=True, null=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20, blank=True, null=True)
    logo = models.ImageField(upload_to='club_logos/', blank=True, null=True)
    banner_image = models.ImageField(upload_to='club_banners/', blank=True, null=True)
    organization = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    leader = models.OneToOneField('ClubLeader', on_delete=models.SET_NULL, null=True, blank=True, related_name='led_club')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    approved_date = models.DateTimeField(blank=True, null=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_clubs')
    rejection_reason = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return self.name
    
    @property
    def member_count(self):
        """Get the count of approved members for this club"""
        return self.clubmember_set.filter(status='approved').count()
    
    @property
    def event_count(self):
        """Get the count of approved events for this club"""
        return self.event_set.filter(status='approved').count()
    
    @property
    def pending_membership_requests_count(self):
        """Get the count of pending membership requests for this club"""
        return self.membershiprequest_set.filter(status='pending').count()
    
    @property
    def upcoming_events_count(self):
        return self.event_set.filter(date_time__gte=timezone.now()).count()
    
class Label(models.Model):
    SOURCE_CHOICE = (
        ('YouTube', 'YOUTUBE'), ('Google', 'GOOGLE'), ('NewsLetter', 'NEWSLETTER')
    )

    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    age = models.IntegerField(default=0)
    phone_number = models.BooleanField(default=True)# (should be new member)    CharField(max_length=20)
    source = models.CharField(choices=SOURCE_CHOICE, max_length=100, null=True)
    profile_picture = models.ImageField(blank=True, null=True)
    special_files = models.FileField(blank=True, null=True)
    organization = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    description = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    email = models.EmailField()
    agent = models.ForeignKey("Agent", on_delete=models.SET_NULL, null=True, blank=True)
    category = models.ForeignKey("Category", related_name="leads", on_delete=models.SET_NULL, null=True, blank=True)
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
class Agent(models.Model):
    user = models.OneToOneField("User", on_delete=models.CASCADE, null=True, blank=True)
    organization = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    
    def __str__(self):
        return self.user.username 
    
class ClubLeader(models.Model):
    user = models.OneToOneField("User", on_delete=models.CASCADE, null=True, blank=True)
    organization = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    club = models.ForeignKey(Club, on_delete=models.CASCADE, null=True, blank=True)
    
    def __str__(self):
        return self.user.username

class ClubMember(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    user = models.OneToOneField("User", on_delete=models.CASCADE, null=True, blank=True)
    organization = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    club_leader = models.ForeignKey("ClubLeader", on_delete=models.SET_NULL, null=True, blank=True)
    club = models.ForeignKey(Club, on_delete=models.CASCADE, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    joined_date = models.DateTimeField(default=timezone.now)
    
    def __str__(self):
        return self.user.username

class MembershipRequest(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    club = models.ForeignKey(Club, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    request_date = models.DateTimeField(auto_now_add=True)
    processed_date = models.DateTimeField(blank=True, null=True)
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_requests')
    message = models.TextField(blank=True, null=True)
    archived = models.BooleanField(default=False)  # For automatic cleanup of old processed requests
    
    class Meta:
        unique_together = ('user', 'club')
    
    def __str__(self):
        return f"{self.user.username} - {self.club.name} ({self.status})"

class Event(models.Model):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    )
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    club = models.ForeignKey(Club, on_delete=models.CASCADE)
    date_time = models.DateTimeField()
    end_time = models.DateTimeField(blank=True, null=True)
    location = models.CharField(max_length=200)
    capacity = models.PositiveIntegerField(default=50)
    registration_deadline = models.DateTimeField(blank=True, null=True)
    event_image = models.ImageField(upload_to='event_images/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_date = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_events')
    approved_date = models.DateTimeField(blank=True, null=True)
    is_public = models.BooleanField(default=True)
    requires_registration = models.BooleanField(default=True)
    rejection_reason = models.TextField(blank=True, null=True)
    admin_notes = models.TextField(blank=True, null=True, help_text="Internal administrative notes for record keeping")
    
    def __str__(self):
        return f"{self.title} - {self.club.name}"
    
    @property
    def registration_count(self):
        return self.eventregistration_set.filter(status='registered').count()
    
    @property
    def attendance_count(self):
        return self.eventregistration_set.filter(attended=True).count()
    
    @property
    def is_full(self):
        return self.registration_count >= self.capacity
    
    @property
    def is_registration_open(self):
        if not self.requires_registration:
            return False
        if self.registration_deadline and timezone.now() > self.registration_deadline:
            return False
        return not self.is_full and self.status == 'approved'

class EventRegistration(models.Model):
    STATUS_CHOICES = (
        ('registered', 'Registered'),
        ('cancelled', 'Cancelled'),
        ('waitlist', 'Waitlist'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='registered')
    registration_date = models.DateTimeField(auto_now_add=True)
    attended = models.BooleanField(default=False)
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        unique_together = ('user', 'event')
    
    def __str__(self):
        return f"{self.user.username} - {self.event.title}"

class EventFeedback(models.Model):
    RATING_CHOICES = (
        (1, '1 - Poor'),
        (2, '2 - Fair'),
        (3, '3 - Good'),
        (4, '4 - Very Good'),
        (5, '5 - Excellent'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    rating = models.IntegerField(choices=RATING_CHOICES)
    feedback_text = models.TextField()
    submitted_date = models.DateTimeField(auto_now_add=True)
    is_anonymous = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('user', 'event')
    
    def __str__(self):
        return f"Feedback for {self.event.title} by {self.user.username}"

class ClubAnnouncement(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_date = models.DateTimeField(auto_now_add=True)
    is_urgent = models.BooleanField(default=False)
    target_audience = models.CharField(max_length=20, choices=[
        ('all', 'All Members'),
        ('leaders', 'Leaders Only'),
        ('members', 'Members Only'),
    ], default='all')
    
    def __str__(self):
        return f"{self.club.name} - {self.title}"
    
    class Meta:
        ordering = ['-created_date']
    
class Category(models.Model):
    name = models.CharField(max_length=30)
    organization = models.ForeignKey("UserProfile", on_delete=models.CASCADE)
    
    def __str__(self):
      return self.name

def post_user_created_signal(sender, instance, created, **kwargs):
    print(instance, created)
    if created:
        UserProfile.objects.create(user=instance)
        
post_save.connect(post_user_created_signal, sender=User)

@receiver(post_save, sender='leads.ClubLeader')
def sync_club_leader_relationship(sender, instance, created, **kwargs):
    """
    Automatically sync Club.leader when ClubLeader.club is updated
    """
    if instance.club:
        # If this ClubLeader is assigned to a club, make sure the club points back to this leader
        if instance.club.leader != instance:
            instance.club.leader = instance
            instance.club.save(update_fields=['leader'])
    
    # If this ClubLeader was previously assigned to a different club, clear that club's leader
    if not created and hasattr(instance, '_previous_club'):
        previous_club = instance._previous_club
        if previous_club and previous_club != instance.club:
            if previous_club.leader == instance:
                previous_club.leader = None
                previous_club.save(update_fields=['leader'])

@receiver(pre_save, sender='leads.ClubLeader')
def store_previous_club(sender, instance, **kwargs):
    """
    Store the previous club assignment before saving
    """
    if instance.pk:
        try:
            previous = ClubLeader.objects.get(pk=instance.pk)
            instance._previous_club = previous.club
        except ClubLeader.DoesNotExist:
            instance._previous_club = None
    else:
        instance._previous_club = None

@receiver(post_save, sender='leads.Club')
def sync_leader_club_relationship(sender, instance, created, **kwargs):
    """
    Automatically sync ClubLeader.club when Club.leader is updated
    """
    if instance.leader:
        # If this Club has a leader assigned, make sure the leader points back to this club
        if instance.leader.club != instance:
            instance.leader.club = instance
            instance.leader.save(update_fields=['club'])
    
    # If this Club was previously assigned to a different leader, clear that leader's club
    if not created and hasattr(instance, '_previous_leader'):
        previous_leader = instance._previous_leader
        if previous_leader and previous_leader != instance.leader:
            if previous_leader.club == instance:
                previous_leader.club = None
                previous_leader.save(update_fields=['club'])

@receiver(pre_save, sender='leads.Club')
def store_previous_leader(sender, instance, **kwargs):
    """
    Store the previous leader assignment before saving
    """
    if instance.pk:
        try:
            previous = Club.objects.get(pk=instance.pk)
            instance._previous_leader = previous.leader
        except Club.DoesNotExist:
            instance._previous_leader = None
    else:
        instance._previous_leader = None


# ================================ SUPPORT TICKET MODELS ================================

class SupportTicket(models.Model):
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    )
    
    CATEGORY_CHOICES = (
        ('technical', 'Technical Issue'),
        ('account', 'Account Problem'),
        ('club', 'Club Management'),
        ('event', 'Event Issue'),
        ('membership', 'Membership Problem'),
        ('other', 'Other'),
    )
    
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    subject = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets')
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"#{self.id} - {self.subject}"
    
    @property
    def response_count(self):
        return self.supportticketresponse_set.count()
    
    @property
    def last_response(self):
        return self.supportticketresponse_set.order_by('-created_at').first()

class SupportTicketResponse(models.Model):
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    response = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_internal = models.BooleanField(default=False)  # For internal admin notes
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Response to #{self.ticket.id} by {self.user.username}"


class MemberMessage(models.Model):
    """Messages sent from club leaders to members"""
    MESSAGE_TYPES = (
        ('club_message', 'Club Message'),
        ('announcement', 'Club Announcement'),
        ('event_notification', 'Event Notification'),
        ('membership_update', 'Membership Update'),
        ('general', 'General Message'),
    )
    
    STATUS_CHOICES = (
        ('unread', 'Unread'),
        ('read', 'Read'),
        ('archived', 'Archived'),
    )
    
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='club_messages')
    member = models.ForeignKey(ClubMember, on_delete=models.CASCADE, related_name='member_messages', null=True, blank=True)
    
    subject = models.CharField(max_length=200)
    message = models.TextField()
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='general')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='unread')
    is_urgent = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Email tracking
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'status']),
            models.Index(fields=['club', 'created_at']),
        ]
    
    def __str__(self):
        return f"Message from {self.sender.get_full_name() or self.sender.username} to {self.recipient.get_full_name() or self.recipient.username}: {self.subject[:50]}"
    
    def mark_as_read(self):
        """Mark message as read"""
        if self.status == 'unread':
            self.status = 'read'
            self.read_at = timezone.now()
            self.save(update_fields=['status', 'read_at'])
    
    def mark_as_archived(self):
        """Archive the message"""
        self.status = 'archived'
        self.save(update_fields=['status'])

