from django.urls import path
from . import account_recovery, analytics, expenses, views

urlpatterns = [
    # Authentication
    path('login/', views.login_view, name='login'),
    path('login/verify/', views.login_2fa_view, name='login_2fa'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('verify-email/', views.verify_email_view, name='verify_email'),
    path('resend-otp/', views.resend_otp_view, name='resend_otp'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('reset-password/', views.reset_password_view, name='reset_password'),
    path('change-password/', views.change_password_view, name='change_password'),

    # Main pages
    path('', views.landing_page, name='landing_page'),
    path('english-test/', views.public_english_test, name='public_english_test'),
    path('english-test/<str:mode>/', views.public_english_test, name='public_english_test_mode'),
    path('english-test-results/', views.english_test_results, name='english_test_results'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('enrolled-courses/', views.enrolled_courses, name='enrolled_courses'),
    path('certificates/', views.certificates, name='certificates'),
    path('course/<int:course_id>/', views.course_learning, name='course_learning'),
    path('settings/', views.account_settings, name='account_settings'),
    path('settings/security/', views.update_security_setting, name='update_security_setting'),
    path('session/ping/', views.session_ping, name='session_ping'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit_view, name='profile_edit'),
    
    # Session Management
    path('settings/sessions/<int:session_id>/revoke/', views.revoke_session, name='revoke_session'),
    path('settings/sessions/revoke-all/', views.revoke_all_other_sessions, name='revoke_all_other_sessions'),
    path('settings/delete-account/', views.delete_account, name='delete_account'),
    
    # Courses (student view)
    path('courses/', views.course_list, name='course_list'),
    path('courses/<int:course_id>/', views.course_detail, name='course_detail'),
    path('courses/<int:course_id>/purchase/', views.purchase_course, name='purchase_course'),
    path('purchase/<int:enrollment_id>/success/', views.purchase_success, name='purchase_success'),
    path('lessons/<int:lesson_id>/', views.lesson_view, name='lesson_view'),
    path('lessons/<int:lesson_id>/next/', views.next_lesson, name='next_lesson'),
    path('lessons/<int:lesson_id>/complete/', views.mark_lesson_complete_api, name='mark_lesson_complete_api'),
    path('modules/<int:module_id>/quiz/', views.quiz_view, name='quiz'),
    path('quiz-history/', views.quiz_history, name='quiz_history'),
    path('courses/<int:course_id>/evaluation/<int:enrollment_id>/', views.course_evaluation, name='course_evaluation'),
    path('courses/<int:course_id>/certificate/<int:evaluation_id>/', views.certificate_view, name='certificate'),
    path('send-certificate-email/', views.send_certificate_email, name='send_certificate_email'),
    path('verify/<str:validation_code>/', views.verify_certificate_view, name='verify_certificate'),
    
    # Course Management (developer only)
    path('manage/courses/', views.manage_courses, name='manage_courses'),
    path('manage/courses/<int:course_id>/edit/', views.edit_course, name='edit_course'),
    path('manage/courses/<int:course_id>/delete/', views.delete_course, name='delete_course'),
    path('manage/courses/<int:course_id>/modules/', views.manage_modules, name='manage_modules'),
    path('manage/modules/<int:module_id>/edit/', views.edit_module, name='edit_module'),
    path('manage/modules/<int:module_id>/delete/', views.delete_module, name='delete_module'),
    path('manage/modules/<int:module_id>/lessons/', views.manage_lessons, name='manage_lessons'),
    path('manage/lessons/<int:lesson_id>/edit/', views.edit_lesson, name='edit_lesson'),
    path('manage/lessons/<int:lesson_id>/delete/', views.delete_lesson, name='delete_lesson'),

    # Material Management (developer + admin)
    path('manage/materials/<str:material_type>/<int:object_id>/', views.manage_materials, name='manage_materials'),
    path('manage/materials/<str:material_type>/<int:object_id>/add/', views.add_material, name='add_material'),
    path('manage/materials/<int:material_id>/edit/', views.edit_material, name='edit_material'),
    path('manage/materials/<int:material_id>/delete/', views.delete_material, name='delete_material'),
    
    # Daily expenses (admin + staff add; admin edits/deletes)
    path('manage/expenses/', expenses.expense_list, name='expense_list'),
    path('manage/expenses/<int:expense_id>/edit/', expenses.expense_edit, name='expense_edit'),
    path('manage/expenses/<int:expense_id>/delete/', expenses.expense_delete, name='expense_delete'),
    
    # Account recovery (admin + staff)
    path('manage/accounts/', account_recovery.account_search, name='account_search'),
    path('manage/accounts/<int:user_id>/', account_recovery.account_detail, name='account_detail'),
    
    # Analytics (admin only)
    path('manage/analytics/', analytics.analytics_dashboard, name='analytics'),
    path('manage/analytics/course/<int:course_id>/evaluations/', analytics.course_evaluation_details, name='course_evaluation_details'),
    path('manage/income-statement/', analytics.income_statement, name='income_statement'),
    
    # Enrollment Management (admin only)
    path('manage/enrollments/', views.manage_enrollments, name='manage_enrollments'),
    path('manage/enrollments/<int:enrollment_id>/approve/', views.approve_enrollment, name='approve_enrollment'),
    path('manage/enrollments/<int:enrollment_id>/reject/', views.reject_enrollment, name='reject_enrollment'),
    
    # Developer panel
    path('developer/', views.developer_panel, name='developer_panel'),
    path('developer/create-user/', views.create_user_view, name='create_user'),
    path('developer/users/', views.user_list_view, name='user_list'),
    path('developer/users/<int:user_id>/toggle-status/', views.toggle_user_status_view, name='toggle_user_status'),
    path('developer/users/<int:user_id>/delete/', views.delete_user_view, name='delete_user'),

    # Instructor management (developer + admin)
    path('manage/instructors/', views.instructor_list, name='instructor_list'),
    path('manage/instructors/create/', views.instructor_create, name='instructor_create'),
    path('manage/instructors/<int:instructor_id>/edit/', views.instructor_edit, name='instructor_edit'),
    path('manage/instructors/<int:instructor_id>/delete/', views.instructor_delete, name='instructor_delete'),

    # Collaborating Institution management (developer + admin)
    path('manage/institutions/', views.institution_list, name='institution_list'),
    path('manage/institutions/create/', views.institution_create, name='institution_create'),
    path('manage/institutions/<int:institution_id>/edit/', views.institution_edit, name='institution_edit'),
    path('manage/institutions/<int:institution_id>/delete/', views.institution_delete, name='institution_delete'),

    # Instructor Request and Earnings
    path('become-instructor/', views.instructor_request_submit, name='instructor_request_submit'),
    path('manage/instructor-requests/', views.instructor_request_list, name='instructor_request_list'),
    path('manage/instructor-requests/<int:request_id>/', views.instructor_request_detail, name='instructor_request_detail'),
    path('instructor/earnings/', views.instructor_earnings, name='instructor_earnings'),
    path('test-email/', views.test_email, name='test_email'),

    # Instructor Course Management
    path('instructor/courses/', views.instructor_courses, name='instructor_courses'),
    path('instructor/courses/create/', views.instructor_course_create, name='instructor_course_create'),
    path('instructor/courses/<int:course_id>/edit/', views.instructor_course_edit, name='instructor_course_edit'),
    path('instructor/courses/<int:course_id>/delete/', views.instructor_course_delete, name='instructor_course_delete'),
    path('instructor/courses/<int:course_id>/modules/', views.instructor_modules, name='instructor_modules'),
    path('instructor/modules/<int:module_id>/edit/', views.instructor_module_edit, name='instructor_module_edit'),
    path('instructor/modules/<int:module_id>/delete/', views.instructor_module_delete, name='instructor_module_delete'),
    path('instructor/modules/<int:module_id>/lessons/', views.instructor_lessons, name='instructor_lessons'),
    path('instructor/lessons/<int:lesson_id>/edit/', views.instructor_lesson_edit, name='instructor_lesson_edit'),
    path('instructor/lessons/<int:lesson_id>/delete/', views.instructor_lesson_delete, name='instructor_lesson_delete'),
    path('instructor/materials/<str:material_type>/<int:object_id>/', views.instructor_materials, name='instructor_materials'),
    path('instructor/materials/<int:material_id>/delete/', views.instructor_material_delete, name='instructor_material_delete'),
]