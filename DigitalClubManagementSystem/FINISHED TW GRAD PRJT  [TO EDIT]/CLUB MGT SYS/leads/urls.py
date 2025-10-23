from django.contrib import admin
from django.urls import path
from .views import (
    lead_list, leads_detail, leads_create, leads_update, leads_delete, 
    LeadListView, LeadDetailView, LeadCreateView, LeadUpdateView, LeadDeleteView, 
    AssignAgentView, CategoryCreateView, CategoryList, CategoryUpdateView, 
    CategoryDetailView, CategoryDeleteView, ClubMemberListView, ClubMemberDetailView, 
    ClubMemberCreateView, ClubMemberUpdateView, ClubMemberDeleteView, ClubLeaderListView, 
    ClubLeaderDetailView, ClubLeaderCreateView, ClubLeaderUpdateView, ClubLeaderDeleteView, 
    AssignClubLeaderView, ClubDirectoryView, ClubDetailView, EventCalendarView, 
    EventDetailView, RequestMembershipView, EventRegistrationView, EventFeedbackView,
    ClubEventListView, ClubEventCreateView, ClubEventUpdateView, AdminDashboardView, 
    ClubApprovalListView, ClubApprovalView, EventApprovalListView, EventApprovalView,
    AssignLeaderToClubView, StudentSignupView, StudentDashboardView, PublicClubDirectoryView,
    PublicClubDetailView, PublicClubEventsView, PublicEventDetailView, MembershipRequestListView, MembershipRequestDetailView,
    PromoteMemberToLeaderView, PublicEventsView, SystemReportsView, UserManagementView,
    SystemSecurityView, ResourceAllocationView, ComplianceMonitoringView, MyMembershipsView, MyEventsView,
    ClubApproveView, ClubRejectView, SupremeAdminLandingView, ClubLeaderDashboardView, ClubCreateRequestView,
    EventCreateRequestView, ClubMembersOnlyView, ClubLeaderAllMembersView, EventCancelView, UserPromotionView,
    UserDeletionView, CustomPasswordResetView, CustomPasswordResetDoneView, CustomPasswordResetConfirmView,
    CustomPasswordResetCompleteView, SupportTicketCreateView, SupportTicketSuccessView, SupportTicketListView,
    SupportTicketDetailView, MyTicketsView, MyTicketDetailView, SupremeAdminClubDeleteView,
    ClubMemberDetailModalView, ClubMemberMessageView, ClubMemberRemoveView,
    MessageCenterView, MessageDetailView, MessageActionView, ClubLeaderConversationHistoryView,
    ClubLeaderMessageCenterView, MemberReplyView, MemberConversationHistoryView, SupremeAdminEventDeleteView
)

app_name="leads"

urlpatterns = [
    #path("all/",home_page) add all/ to reflect this view
    path("", LeadListView.as_view(),name="lead_list"),
    path("<int:pk>/",LeadDetailView.as_view(),name="lead_detail"),
    path("<int:pk>/update/",LeadUpdateView.as_view(),name="lead_update"),
    path("<int:pk>/delete/",LeadDeleteView.as_view(),name="lead_delete"),
    path("create/",LeadCreateView.as_view(),name="lead_create"),
    path("<int:pk>/assign_agent/",AssignAgentView.as_view(),name="assign_agent"),
    path("<int:pk>/category/", CategoryUpdateView.as_view(), name='lead_category_update'),
    path("categories/",CategoryList.as_view(),name="category_list"),
    path("categories/create/", CategoryCreateView.as_view(), name='category_create'),
    path("<int:pk>/category_detail/",CategoryDetailView.as_view(),name="category_detail"),
    path("<int:pk>/category_update/",CategoryUpdateView.as_view(),name="category_update"),
    path("<int:pk>/category_delete/",CategoryDeleteView.as_view(),name="category_delete"),
    
    # Club Member URLs
    path("members/", ClubMemberListView.as_view(), name="club_member_list"),
    path("members/<int:pk>/", ClubMemberDetailView.as_view(), name="club_member_detail"),
    path("members/create/", ClubMemberCreateView.as_view(), name="club_member_create"),
    path("members/<int:pk>/update/", ClubMemberUpdateView.as_view(), name="club_member_update"),
    path("members/<int:pk>/delete/", ClubMemberDeleteView.as_view(), name="club_member_delete"),
    path("members/<int:pk>/assign_leader/", AssignClubLeaderView.as_view(), name="assign_club_leader"),
    path("members/<int:pk>/promote-to-leader/", PromoteMemberToLeaderView.as_view(), name="promote_member_to_leader"),
    
    # Club Leader URLs
    path("leaders/", ClubLeaderListView.as_view(), name="club_leader_list"),
    path("leaders/<int:pk>/", ClubLeaderDetailView.as_view(), name="club_leader_detail"),
    path("leaders/create/", ClubLeaderCreateView.as_view(), name="club_leader_create"),
    path("leaders/<int:pk>/update/", ClubLeaderUpdateView.as_view(), name="club_leader_update"),
    path("leaders/<int:pk>/delete/", ClubLeaderDeleteView.as_view(), name="club_leader_delete"),
    
    # Club Leader Assignment URL
    path("<int:pk>/assign-leader/", AssignLeaderToClubView.as_view(), name="assign_leader_to_club"),
    
    # ================================ CLUB LEADER PORTAL URLS ================================
    
    # Club Leader Dashboard (Separate Login System)
    path("leader-dashboard/", ClubLeaderDashboardView.as_view(), name="club_leader_dashboard"),
    
    # Club Creation Requests (Requires Supreme Admin Approval)
    path("request-club/", ClubCreateRequestView.as_view(), name="club_create_request"),
    
    # Event Creation Requests (Requires Supreme Admin Approval)
    path("request-event/", EventCreateRequestView.as_view(), name="event_create_request"),
    
   
   
    
    # Club Member Management URLs (For Club Leaders)
    path("members/<int:pk>/details-modal/", ClubMemberDetailModalView.as_view(), name="club_member_detail_modal"),
    path("members/<int:pk>/message/", ClubMemberMessageView.as_view(), name="club_member_message"),
    path("members/<int:pk>/remove/", ClubMemberRemoveView.as_view(), name="club_member_remove"),
    
    # All Members from All Leader's Clubs
    path("all-my-members/", ClubLeaderAllMembersView.as_view(), name="club_leader_all_members"),
    
    # Club Members Only View (For Club Leaders)
    path("clubs/<int:club_id>/members-only/", ClubMembersOnlyView.as_view(), name="club_members_only"),
    
    # ================================ /CLUB LEADER PORTAL URLS ================================
    
    # ================================ EVENT MANAGEMENT URLS ================================
    
    # Club Directory URLs (For Students/Users)
    path("clubs/", ClubDirectoryView.as_view(), name="club_directory"),
    path("clubs/<int:pk>/", ClubDetailView.as_view(), name="club_detail"),
    path("clubs/<int:club_pk>/events/", PublicClubEventsView.as_view(), name="club_events"),
    path("clubs/<int:club_pk>/request-membership/", RequestMembershipView.as_view(), name="request_membership"),
    
    # Event Calendar URLs
    path("events/", EventCalendarView.as_view(), name="event_calendar"),
    path("events/<int:pk>/", EventDetailView.as_view(), name="event_detail"),
    path("events/<int:event_pk>/register/", EventRegistrationView.as_view(), name="event_registration"),
    path("events/<int:event_pk>/feedback/", EventFeedbackView.as_view(), name="event_feedback"),
    
    # Club Event URLs (For Club Leaders)
    path("events/my-events/", ClubEventListView.as_view(), name="club_event_list"),
    path("clubs/<int:club_pk>/events/create/", ClubEventCreateView.as_view(), name="club_event_create"),
    path("events/<int:pk>/update/", ClubEventUpdateView.as_view(), name="club_event_update"),
    path("events/<int:pk>/cancel/", EventCancelView.as_view(), name="event_cancel"),
    
    # Club Approval URLs (For Admins)
    path("clubs/approval/", ClubApprovalListView.as_view(), name="club_approval_list"),
    path("clubs/approval/<int:pk>/", ClubApprovalView.as_view(), name="club_approval_detail"),
    path("clubs/<int:pk>/approve/", ClubApproveView.as_view(), name="club_approve"),
    path("clubs/<int:pk>/reject/", ClubRejectView.as_view(), name="club_reject"),
    
    # Supreme Admin Club Deletion (Exclusive Authority)
    path("clubs/<int:pk>/supreme-delete/", SupremeAdminClubDeleteView.as_view(), name="supreme_admin_club_delete"),
    
    # Event Approval URLs (For Admins)
    path("events/approval/", EventApprovalListView.as_view(), name="event_approval_list"),
    path("events/approval/<int:pk>/", EventApprovalView.as_view(), name="event_approval_detail"),
    
    # Public Club Directory (for students)
    path("discover/", PublicClubDirectoryView.as_view(), name="public_club_directory"),
    path("discover/<int:pk>/", PublicClubDetailView.as_view(), name="public_club_detail"),
    path("discover/<int:club_pk>/events/", PublicClubEventsView.as_view(), name="public_club_events"),
    path("public-events/", PublicEventsView.as_view(), name="public_events"),
    path("public-events/<int:pk>/", PublicEventDetailView.as_view(), name="public_event_detail"),
    
    # Events (commented out non-existent views)
    # path("events/search/", EventSearchView.as_view(), name="event_search"),
    # path("events/<int:pk>/attendance/", AttendanceView.as_view(), name="event_attendance"),
    
    # Admin URLs (For Activity Center Staff)
    path("admin-dashboard/", AdminDashboardView.as_view(), name="admin_dashboard"),
    
    # Supreme Admin Command Center
    path("supreme-admin/", SupremeAdminLandingView.as_view(), name="supreme_admin_landing"),
    
    # ================================ ACTIVITY CENTER STAFF ADMINISTRATIVE URLS ================================
    
    # System Reports & Analytics
    path("admin/reports/", SystemReportsView.as_view(), name="system_reports"),
    
    # User Management
    path("admin/users/", UserManagementView.as_view(), name="user_management"),
    
    # User Promotion (AJAX endpoint)
    path("admin/users/promote/", UserPromotionView.as_view(), name="user_promotion"),
    
    # User Deletion (AJAX endpoint)
    path("admin/users/delete/", UserDeletionView.as_view(), name="user_deletion"),
    
    # System Security
    path("admin/security/", SystemSecurityView.as_view(), name="system_security"),
    
    # Resource Allocation
    path("admin/resources/", ResourceAllocationView.as_view(), name="resource_allocation"),
    
    # Compliance Monitoring
    path("admin/compliance/", ComplianceMonitoringView.as_view(), name="compliance_monitoring"),
    
    # ================================ /ACTIVITY CENTER STAFF ADMINISTRATIVE URLS ================================
    
    # Student Dashboard
    path("dashboard/", StudentDashboardView.as_view(), name="student_dashboard"),
    
    # Student-specific views
    path("my-memberships/", MyMembershipsView.as_view(), name="my_memberships"),
    path("my-events/", MyEventsView.as_view(), name="my_events"),
    
    # Message Center (For Students)
    path("messages/", MessageCenterView.as_view(), name="message_center"),
    path("messages/<int:pk>/", MessageDetailView.as_view(), name="message_detail"),
    path("messages/<int:message_id>/reply/", MemberReplyView.as_view(), name="member_reply"),
    
    # Supreme Admin Event Management
    path("events/<int:pk>/delete/", SupremeAdminEventDeleteView.as_view(), name="supreme_admin_event_delete"),
    path("messages/action/", MessageActionView.as_view(), name="message_action"),
    path("messages/club/<int:club_id>/history/", MemberConversationHistoryView.as_view(), name="member_conversation_history"),
    
    # Club Leader Message Center and Conversation History
    path("leader-messages/", ClubLeaderMessageCenterView.as_view(), name="leader_message_center"),
    path("conversation/<int:member_id>/", ClubLeaderConversationHistoryView.as_view(), name="conversation_history"),
    
    # Membership Requests (Admin)
    path("membership-requests/", MembershipRequestListView.as_view(), name="membership_request_list"),
    path("membership-requests/<int:pk>/", MembershipRequestDetailView.as_view(), name="membership_request_detail"),
    # path("membership-requests/<int:pk>/process/", MembershipRequestProcessView.as_view(), name="membership_request_process"),
    
    # ================================ PASSWORD RESET URLS ================================
    
    # Password Reset URLs
    path("password-reset/", CustomPasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", CustomPasswordResetDoneView.as_view(), name="password_reset_done"),
    path("password-reset-confirm/<uidb64>/<token>/", CustomPasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("password-reset-complete/", CustomPasswordResetCompleteView.as_view(), name="password_reset_complete"),
    
    # ================================ SUPPORT TICKET SYSTEM URLS ================================
    
    # Support Ticket URLs (For Users)
    path("support/", SupportTicketCreateView.as_view(), name="support_ticket_create"),
    path("support/success/", SupportTicketSuccessView.as_view(), name="support_ticket_success"),
    path("my-tickets/", MyTicketsView.as_view(), name="my_tickets"),
    path("my-tickets/<int:pk>/", MyTicketDetailView.as_view(), name="my_ticket_detail"),
    
    # Support Ticket Management URLs (For Admins)
    path("admin/support/", SupportTicketListView.as_view(), name="support_ticket_list"),
    path("admin/support/<int:pk>/", SupportTicketDetailView.as_view(), name="support_ticket_detail"),
    
    # Club Announcements (commented out non-existent views)
    # path("clubs/<int:club_pk>/announcements/", ClubAnnouncementListView.as_view(), name="club_announcements"),
    # path("clubs/<int:club_pk>/announcements/create/", ClubAnnouncementCreateView.as_view(), name="club_announcement_create"),
    # path("clubs/<int:club_pk>/announcements/<int:pk>/update/", ClubAnnouncementUpdateView.as_view(), name="club_announcement_update"),
    # path("clubs/<int:club_pk>/announcements/<int:pk>/delete/", ClubAnnouncementDeleteView.as_view(), name="club_announcement_delete"),
]

#------------------------------------SECOND PHASE DEV [USING FUNCTION BASED VIEWS INSTEAD OF CLASS/GENERIC BASED VIEWS]------------------------------------#

# urlpatterns = [
#     #path("all/",home_page) add all/ to reflect this view
#     path("",lead_list,name="lead_list"),
#     path("<int:pk>/",leads_detail,name="lead_detail"),
#     path("<int:pk>/update/",leads_update,name="lead_update"),
#     path("<int:pk>/delete/",leads_delete,name="lead_delete"),
#     path("create/",leads_create,name="lead_create"),
# ]
#------------------------------------/SECOND PHASE DEV [USING FUNCTION BASED VIEWS INSTEAD OF CLASS/GENERIC BASED VIEWS]------------------------------------#
