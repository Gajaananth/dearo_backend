from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Count, Q
from django.utils import timezone
from django.http import HttpResponse
from datetime import datetime, timedelta
import csv

from .models import Officer, Customer, Visit
from .serializers import *

class OfficerViewSet(viewsets.ModelViewSet):
    queryset = Officer.objects.filter(is_active=True)
    serializer_class = OfficerSerializer
    permission_classes = [permissions.IsAdminUser]

    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def login(self, request):
        serializer = OfficerLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            from rest_framework_simplejwt.tokens import RefreshToken
            refresh = RefreshToken.for_user(user)
            
            user_data = OfficerSerializer(user).data
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': user_data
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CustomerViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Customer.objects.all()
        
        # Filter by branch for non-superusers
        user = self.request.user
        if not user.is_superuser and user.branch:
            queryset = queryset.filter(branch=user.branch)
        
        # Search functionality
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(loan_number__icontains=search) |
                Q(nic__icontains=search) |
                Q(address__icontains=search)
            )
        
        return queryset

    @action(detail=True, methods=['get'])
    def visit_history(self, request, pk=None):
        customer = self.get_object()
        visits = customer.visits.all().order_by('-timestamp')
        serializer = VisitSerializer(visits, many=True)
        return Response(serializer.data)

class VisitViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return VisitCreateSerializer
        return VisitSerializer

    def get_queryset(self):
        queryset = Visit.objects.select_related('customer', 'officer')
        
        user = self.request.user
        if not user.is_superuser:
            if user.role == 'field_officer':
                queryset = queryset.filter(officer=user)
            elif user.branch:
                queryset = queryset.filter(officer__branch=user.branch)
        
        # Date filtering
        date = self.request.query_params.get('date', None)
        if date:
            try:
                filter_date = datetime.strptime(date, '%Y-%m-%d').date()
                queryset = queryset.filter(timestamp__date=filter_date)
            except ValueError:
                pass
        
        return queryset.order_by('-timestamp')

    def perform_create(self, serializer):
        serializer.save(officer=self.request.user)

    @action(detail=False, methods=['get'])
    def export_csv(self, request):
        user = request.user
        date = request.query_params.get('date', None)
        
        if not date:
            return Response({'error': 'Date parameter is required'}, status=400)
        
        try:
            filter_date = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)
        
        visits = self.get_queryset().filter(timestamp__date=filter_date)
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="visits_{date}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Customer', 'Loan Number', 'Officer', 'Branch', 'GPS Location', 'Loan Status', 'Timestamp', 'Notes'])
        
        for visit in visits:
            writer.writerow([
                visit.customer.name,
                visit.customer.loan_number,
                visit.officer.username,
                visit.officer.branch,
                f"{visit.gps_lat}, {visit.gps_long}",
                visit.loan_status,
                visit.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                visit.notes
            ])
        
        return response

class DashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        today = timezone.now().date()
        
        # Base querysets
        if user.is_superuser or user.role == 'superuser':
            visits_queryset = Visit.objects.all()
            customers_queryset = Customer.objects.all()
            officers_queryset = Officer.objects.filter(is_active=True)
        else:
            visits_queryset = Visit.objects.filter(officer__branch=user.branch)
            customers_queryset = Customer.objects.filter(branch=user.branch)
            officers_queryset = Officer.objects.filter(branch=user.branch, is_active=True)
        
        stats = {
            'total_visits': visits_queryset.count(),
            'visits_today': visits_queryset.filter(timestamp__date=today).count(),
            'total_customers': customers_queryset.count(),
            'active_officers': officers_queryset.count(),
        }
        
        # Branch-wise visits (for admin/superuser)
        if user.is_superuser or user.role in ['superuser', 'manager']:
            stats['visits_by_branch'] = dict(
                Visit.objects.values('officer__branch')
                .annotate(count=Count('id'))
                .values_list('officer__branch', 'count')
            )
        
        # Recent visits
        stats['recent_visits'] = VisitSerializer(
            visits_queryset.select_related('customer', 'officer')[:10], 
            many=True
        ).data
        
        serializer = DashboardStatsSerializer(stats)
        return Response(serializer.data)# -----------------------------------------
# JWT Custom Token View
# -----------------------------------------
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
