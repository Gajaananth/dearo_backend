from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import Officer, Customer, Visit
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
class OfficerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Officer
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'role', 'branch', 'phone', 'is_active']
        read_only_fields = ['id']

class OfficerLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        username = data.get('username')
        password = data.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if user:
                if not user.is_active:
                    raise serializers.ValidationError("User account is disabled.")
                data['user'] = user
            else:
                raise serializers.ValidationError("Unable to log in with provided credentials.")
        else:
            raise serializers.ValidationError("Must include 'username' and 'password'.")
        return data

class CustomerSerializer(serializers.ModelSerializer):
    recent_visit = serializers.SerializerMethodField()
    
    class Meta:
        model = Customer
        fields = '__all__'
    
    def get_recent_visit(self, obj):
        last_visit = obj.visits.order_by('-timestamp').first()
        if last_visit:
            return {
                'date': last_visit.timestamp,
                'status': last_visit.loan_status,
                'officer': last_visit.officer.username
            }
        return None

class VisitCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Visit
        fields = [
            'customer', 'visit_type', 'gps_lat', 'gps_long', 
            'location_accuracy', 'photo', 'loan_status', 'notes',
            'customer_feedback', 'customer_name', 'customer_id_or_nic'
        ]
    
    def create(self, validated_data):
        validated_data['officer'] = self.context['request'].user
        return super().create(validated_data)

class VisitSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    officer_name = serializers.CharField(source='officer.username', read_only=True)
    customer_loan_number = serializers.CharField(source='customer.loan_number', read_only=True)
    
    class Meta:
        model = Visit
        fields = '__all__'

class DashboardStatsSerializer(serializers.Serializer):
    total_visits = serializers.IntegerField()
    visits_today = serializers.IntegerField()
    total_customers = serializers.IntegerField()
    active_officers = serializers.IntegerField()
    visits_by_branch = serializers.DictField()
    recent_visits = VisitSerializer(many=True)# -----------------------------------------
# JWT Custom Token Serializer
# -----------------------------------------


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data['username'] = self.user.username
        data['role'] = getattr(self.user, 'role', 'field_officer')
        data['branch'] = getattr(self.user, 'branch', None)
        return data
