from django.shortcuts import render
from rest_framework.permissions import AllowAny
from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from django.conf import settings
from .models import Business, User, Income, Invoice, Customer, Expense, Vendor, Plan, Subscription, Business, BusinessMember, SubscriptionPayment
from uuid import uuid4
from rest_framework import status
from rest_framework_simplejwt.tokens import AccessToken
from django.http import HttpResponse
from .serializers import (UserSerializer, IncomeSerializer, 
                          CustomerSerializer, CreateInvoiceSerializer,
                          SInvoiceSerializer, CreateIncomeSerializer, 
                          SIncomeSerializer, ExpenseSerializer, 
                          VendorSerializer, SExpenseSerializer, PlanSerializer, 
                          SubscriptionSerializer,
                          CreateSubscriptionSerializer, UpdateSubscriptionSerializer)
from datetime  import datetime, timedelta
from .authentication import MongoJWTAuthentication
from rest_framework.permissions import IsAuthenticated
from .permissions import HasActiveSubscription, CanCreateCustomer, CanCreateInvoice

# Create your views here.

def name(request):
    return HttpResponse("My name is Precious")

""" POST   SBB/v1/api/auth/register/
POST   SBB/v1/api/auth/login
GET    SBB/v1/api/auth/profile/
PUT    SBB/v1/api/auth/profile/ """

import uuid

from datetime import datetime, timedelta
from uuid import uuid4

from django.conf import settings

from .models import (
    Plan,
    Subscription,
    SubscriptionPayment
)


def create_test_subscription(user, business):

    # Allow dummy data only in the test environment
    if not getattr(settings, "ENABLE_TEST_SIGNUP_DATA", False):
        return None

    now = datetime.utcnow()

    # ----------------------------------------
    # 1. Create or retrieve dummy plan
    # ----------------------------------------

    plan = Plan.objects(
        planid="PLAN-TEST01"
    ).first()

    if not plan:

        plan = Plan(
            planid="PLAN-TEST01",
            name="Test Premium Plan",
            price=10.00,
            billing_cycle="monthly",
            max_customers=1000,
            max_invoices=1000,
            max_users=10,
            active=True,
            created_at=now
        )

        plan.save()

    # ----------------------------------------
    # 2. Create dummy subscription
    # ----------------------------------------

    subscription = Subscription.objects(
        businessid=business,
        status="active"
    ).first()

    if not subscription:

        subscription = Subscription(
            subscriptionid=f"SUB-{uuid4().hex[:8].upper()}",
            businessid=business,
            planid=plan,
            status="active",
            start_date=now,
            end_date=now + timedelta(days=30),
            created_at=now,
            updated_at=now
        )

        subscription.save()

    # Do not create dummy payments for real subscriptions
    if subscription.planid != plan:
        return None

    # ----------------------------------------
    # 3. Create dummy subscription payment
    # ----------------------------------------

    payment = SubscriptionPayment.objects(
        subscriptionid=subscription
    ).first()

    if not payment:

        payment = SubscriptionPayment(
            paymentid=f"PAY-{uuid4().hex[:8].upper()}",
            userid=user,
            subscriptionid=subscription,
            amount=plan.price,
            payment_method="test",
            transaction_reference=(
                f"TEST-TXN-{uuid4().hex[:12].upper()}"
            ),
            status="success",
            created_at=now
        )

        payment.save()

    # ----------------------------------------
    # 4. Return created records
    # ----------------------------------------

    return {
        "plan": plan,
        "subscription": subscription,
        "payment": payment
    }

class RegisterBusiness(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        try:
            # --------------------------------
            # Get user data
            # --------------------------------
            first_name = request.data.get("first_name")
            last_name = request.data.get("last_name")
            email = request.data.get("email")
            password = request.data.get("password")

            # --------------------------------
            # Get business data
            # --------------------------------
            b_name = request.data.get("business_name")
            b_email = request.data.get("business_email")
            b_phone = request.data.get("business_phone")
            b_address = request.data.get("business_address")

            # --------------------------------
            # Validate required fields
            # --------------------------------
            if not first_name:
                return Response(
                    {"error": "First name is required"},
                    status=400
                )

            if not last_name:
                return Response(
                    {"error": "Last name is required"},
                    status=400
                )

            if not email:
                return Response(
                    {"error": "Email is required"},
                    status=400
                )

            if not password:
                return Response(
                    {"error": "Password is required"},
                    status=400
                )

            if not b_name:
                return Response(
                    {"error": "Business name is required"},
                    status=400
                )

            # --------------------------------
            # Check if user already exists
            # --------------------------------
            existing_user = User.objects(email=email).first()

            if existing_user:
                return Response(
                    {"error": "A user with this email already exists"},
                    status=400
                )

            # --------------------------------
            # Hash password
            # --------------------------------
            # hashed_password = bcrypt.hashpw(
            #     password.encode("utf-8"),
            #     bcrypt.gensalt()
            # ).decode("utf-8")

            # --------------------------------
            # Create User
            # --------------------------------
            user = User(
                userid=str(uuid.uuid4()),
                first_name=first_name,
                last_name=last_name,
                email=email,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            user.set_password(password)
            user.save()

            # --------------------------------
            # Create Business
            # --------------------------------
            business = Business(
                businessid=str(uuid.uuid4()),
                business_name=b_name,
                business_email=b_email,
                business_phone=b_phone,
                business_address=b_address,
                created_by=user,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )

            business.save()

            # --------------------------------
            # Create BusinessMember
            # --------------------------------
            member = BusinessMember(
                businessid=business,
                userid=user,
                role="owner",
                active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )

            member.save()
            create_test_subscription(user, business)

            # --------------------------------
            # Response
            # --------------------------------
            return Response(
                {
                    "message": "Business account created successfully",

                    "user": {
                        "userid": user.userid,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "email": user.email,
                        "role": member.role
                    },

                    "business": {
                        "businessid": business.businessid,
                        "name": business.business_name,
                        "email": business.business_email,
                        "phone": business.business_phone,
                        "address": business.business_address
                    }
                },
                status=201
            )

        except Exception as e:

            return Response(
                {
                    "error": str(e)
                },
                status=400
            )

class register(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        try:
            data = UserSerializer(data=request.data)
            if data.is_valid():
                validated_data = data.validated_data
                user = User(userid=str(uuid4()),
                first_name=validated_data["first_name"],
                last_name=validated_data["last_name"],
                email=validated_data["email"],
                business_name = validated_data["business_name"],
                created_at = datetime.now())
                user.set_password(validated_data["password"])
                user.save()
                return Response({"success":"user registered successfully"}, status=201)
            else:
                return Response({"error":"forbidden"}, status=403)
        except Exception as e:
            return Response({"error":str(e)},status=400)



class login(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {"detail": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        if not user.check_password(password):
            return Response(
                {"detail": "Invalid password"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        token = AccessToken()
        token["userid"] = str(user.userid)
        token["email"] = user.email
        response = Response(
            {
                "message": "Login succeeded",
                "access": str(token),
                "userid": str(user.userid),
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "platform_role": getattr(user, "platform_role", None),
                "created_at": user.created_at
            },
            status=status.HTTP_200_OK
        )

        response.set_cookie(
            key="access_token",
            value=str(token),
            httponly=False,   # True in production
            secure=False,     # True in production (HTTPS)
            samesite="Lax",
            max_age=420
        )

        return response

class profile(APIView):
    authentication_classes = [MongoJWTAuthentication]
    #permission_classes = [AllowAny]
    def put(self, request, email):
        try:
            user = User.objects.get(email=email)

            serializer = UserSerializer(user, data=request.data, partial=True)

            if serializer.is_valid():
                validated_data = serializer.validated_data
                if "first_name" in validated_data:
                    user.first_name = validated_data.get("first_name", user.first_name)
                if "last_name" in validated_data:
                    user.last_name = validated_data.get("last_name", user.last_name)
                if "email" in validated_data:
                    user.email = validated_data.get("email", user.email)
                if "password" in validated_data:
                    user.set_password(validated_data["password"])
                if "business_name" in validated_data:
                    user.business_name = validated_data.get("business_name", user.business_name)
                user.save()
                return Response(UserSerializer(user).data, status=200)
            return Response(serializer.errors, status=400)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=404)


class get_all_profile(APIView):
    authentication_classes = [MongoJWTAuthentication]
    def get(self, request,):
        try:
            users = User.objects.all()
            serialized_user = UserSerializer(users, many=True)
            return Response(serialized_user.data, status=200)
        except User.DoesNotExist:
            return Response({"error":"User not found"}, status=400)

class CreateInvoice(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription,
        CanCreateInvoice
    ]
    def post(self, request):
        try:
            serializer = CreateInvoiceSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            validated_data = serializer.validated_data
            # --------------------------------
            # Get the user's business
            # --------------------------------
            member = BusinessMember.objects.get(
                userid=request.user,
                active=True
            )

            business = member.businessid
            customer = None
            customerid = validated_data.get("customerid")
            if customerid:
                customer = Customer.objects.get(customerid=customerid)
            invoice = Invoice(
                userid=request.user,
                customer_id=customer,
                businessid = business,
                invoice_no=f"INV-{datetime.now().strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}",
                amount=validated_data["amount"],
                due_date=validated_data.get("due_date"),
                status=validated_data["status"],
                created_at=datetime.now()
            )
            invoice.save()
            return Response(
                {"success": "Invoice registered successfully"},
                status=201
            )
        except Customer.DoesNotExist:
            return Response(
                {"error": "Customer not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )


class UpdateInvoice(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]

    def put(self, request, id):
        try:
            serializer = CreateInvoiceSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            validated_data = serializer.validated_data

            # Get invoice belonging to the authenticated user
            invoice = Invoice.objects.get(id=id, userid=request.user)

            # Update customer if provided
            customerid = validated_data.get("customerid")
            if customerid:
                customer = Customer.objects.get(customerid=customerid)
                invoice.customer_id = customer

            # Update invoice fields
            invoice.amount = validated_data["amount"]
            invoice.due_date = validated_data.get("due_date")
            invoice.status = validated_data["status"]
            invoice.updated_at = datetime.now()

            invoice.save()

            return Response(
                {"success": "Invoice updated successfully"},
                status=200
            )

        except Invoice.DoesNotExist:
            return Response(
                {"error": "Invoice not found"},
                status=404
            )

        except Customer.DoesNotExist:
            return Response(
                {"error": "Customer not found"},
                status=404
            )

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )


class SearchInvoice(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            invoice_no = request.GET.get("invoice_no")
            customerid = request.GET.get("customerid")
            start_date = request.GET.get("start_date")
            end_date = request.GET.get("end_date")

            invoices = Invoice.objects.filter(userid=request.user)

            # Filter by invoice number
            if invoice_no:
                invoices = invoices.filter(invoice_no__icontains=invoice_no)

            # Filter by customer
            if customerid:
                customer = Customer.objects.get(customerid=customerid)
                invoices = invoices.filter(customer_id=customer)

            # Filter by start date
            if start_date:
                start_date = datetime.strptime(start_date, "%Y-%m-%d")
                invoices = invoices.filter(created_at__gte=start_date)

            # Filter by end date
            if end_date:
                end_date = datetime.strptime(end_date, "%Y-%m-%d").replace(
                    hour=23, minute=59, second=59
                )
                invoices = invoices.filter(created_at__lte=end_date)

            serializer = SInvoiceSerializer(invoices, many=True)

            return Response(serializer.data, status=200)

        except Customer.DoesNotExist:
            return Response(
                {"error": "Customer not found"},
                status=404
            )

        except ValueError:
            return Response(
                {"error": "Date format should be YYYY-MM-DD"},
                status=400
            )

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class DeleteInvoice(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def delete(self, request, invoice_no):
        try:
            invoice = Invoice.objects.get(
                invoice_no=invoice_no,
                userid=request.user
            )
            invoice.delete()
            return Response(
                {"success": "Invoice deleted successfully"},
                status=200
            )
        except Invoice.DoesNotExist:
            return Response(
                {"error": "Invoice not found"},
                status=404
            )


class CreateCustomer(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription,
        CanCreateCustomer
    ]
    def post(self, request):
        try:
            data = CustomerSerializer(data=request.data)
            data.is_valid(raise_exception=True)
            validated_data = data.validated_data
            # --------------------------------
            # Get the user's business
            # --------------------------------
            member = BusinessMember.objects.get(
                userid=request.user,
                active=True
            )

            business = member.businessid
            customer = Customer(customerid=str(uuid4()),
            userid=request.user,
            businessid=business,
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
            business_name=validated_data["business_name"],
            email=validated_data["email"],
            phone_number = validated_data["phone_number"],
            address = validated_data["address"],
            created_at = datetime.now(),
            updated_at = datetime.now())
            customer.save()
            return Response({"success":"Customer registered successfully"}, status=201)
        except Exception as e:
            return Response({"error":str(e)},status=400)
        

class UpdateCustomer(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def put(self, request, customerid):
        try:
            customer = Customer.objects.get(customerid=customerid)
            serializer = CustomerSerializer(
                data=request.data,
                partial=True
            )
            serializer.is_valid(raise_exception=True)
            for key, value in serializer.validated_data.items():
                setattr(customer, key, value)
            customer.updated_at = datetime.now()
            customer.save()
            return Response(
                {"success": "Customer updated successfully"},
                status=200
            )
        except Customer.DoesNotExist:
            return Response(
                {"error": "Customer not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class DeleteCustomer(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def delete(self, request, customerid):
        try:
            customer = Customer.objects.get(customerid=customerid)
            customer.delete()
            return Response(
                {"success": "Customer deleted successfully"},
                status=200
            )
        except Customer.DoesNotExist:
            return Response(
                {"error": "Customer not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class GetCustomer(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    
    def get(self, request, customerid):
        try:
            customer = Customer.objects.get(customerid=customerid)
            serialized_customer = CustomerSerializer(customer)
            return Response(serialized_customer.data, status=200)
        except Customer.DoesNotExist:
            return Response({"error":"Customer not found"}, status=400)

class ListALlCustomers(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]
    def get(self, request):
        try:
            customers = Customer.objects.all()
            serialized_customer = CustomerSerializer(customers, many=True)
            return Response(serialized_customer.data, status=200)
        except Customer.DoesNotExist:
            return Response({"error":"Customer not found"}, status=400)


class Post_Income(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [AllowAny]
    def post(self, request):
        try:
            serializer = IncomeSerializer(data=request.data)
            if serializer.is_valid():
                validated_data = serializer.validated_data
                invoice = None
                invoiceid = validated_data.get("invoiceid")
                if invoiceid:
                    invoice = Invoice.objects.get(id=invoiceid)
                income = Income(
                    incomeid =str(uuid4()),
                    userid=request.user,
                    invoiceid=invoice,
                    source=validated_data["source"],
                    amount=validated_data["amount"],
                    description=validated_data.get("description"),
                    transaction_date=datetime.now(),
                    created_at=datetime.now()
                )
                income.save()
                return Response({
                    "success": "Income created successfully",
                    "income_id": str(income.id)
                }, status=201)
            return Response(serializer.errors, status=400)
        except Invoice.DoesNotExist:
            return Response({
                "error": "Invoice not found"
            }, status=404)
        except Exception as e:
            return Response({
                "error": str(e)
            }, status=400)


class CreateIncome(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def post(self, request):
        try:
            serializer = CreateIncomeSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            validated_data = serializer.validated_data
            invoice = None
            invoice_no = validated_data.get("invoice_no")
            if invoice_no:
                invoice = Invoice.objects.get(invoice_no=invoice_no)
            income = Income(
                incomeid=uuid4().hex,
                userid=request.user,
                invoiceid=invoice,
                source=validated_data["source"],
                amount=validated_data["amount"],
                description=validated_data.get("description", ""),
                transaction_date=validated_data["transaction_date"],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            income.save()
            return Response(
                {"success": "Income created successfully"},
                status=201
            )
        except Invoice.DoesNotExist:
            return Response(
                {"error": "Invoice not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class ListAllIncome(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            income = Income.objects.filter(userid=request.user)

            serializer = SIncomeSerializer(income, many=True)

            return Response(serializer.data, status=200)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class UpdateIncome(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]

    def put(self, request, incomeid):
        try:
            serializer = IncomeSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            validated_data = serializer.validated_data

            income = Income.objects.get(
                incomeid=incomeid,
                userid=request.user
            )

            invoice_no = validated_data.get("invoice_no")

            if invoice_no:
                income.invoiceid = Invoice.objects.get(invoice_no=invoice_no)
            #else:
            #    income.invoiceid = None
            income.source = validated_data["source"]
            income.amount = validated_data["amount"]
            income.description = validated_data.get("description", "")
            income.transaction_date = validated_data["transaction_date"]
            income.updated_at = datetime.utcnow()
            income.save()

            return Response(
                {"success": "Income updated successfully"},
                status=200
            )

        except Income.DoesNotExist:
            return Response(
                {"error": "Income not found"},
                status=404
            )

        except Invoice.DoesNotExist:
            return Response(
                {"error": "Invoice not found"},
                status=404
            )

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class DeleteIncome(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def delete(self, request, incomeid):
        try:
            income = Income.objects.get(
                incomeid=incomeid,
                userid=request.user
            )

            income.delete()

            return Response(
                {"success": "Income deleted successfully"},
                status=200
            )
        except Income.DoesNotExist:
            return Response(
                {"error": "Income not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )


class SearchIncome(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            incomeid = request.GET.get("incomeid")
            invoiceid = request.GET.get("invoiceid")
            source = request.GET.get("source")
            start_date = request.GET.get("start_date")
            end_date = request.GET.get("end_date")

            incomes = Income.objects.filter(userid=request.user)

            # Filter by income ID
            if incomeid:
                incomes = incomes.filter(incomeid__icontains=incomeid)

            # Filter by invoice
            if invoiceid:
                invoice = Invoice.objects.get(id=invoiceid)
                incomes = incomes.filter(invoiceid=invoice)

            # Filter by source
            if source:
                incomes = incomes.filter(source__icontains=source)

            # Filter by start date
            if start_date:
                start_date = datetime.strptime(start_date, "%Y-%m-%d")
                incomes = incomes.filter(transaction_date__gte=start_date)

            # Filter by end date
            if end_date:
                end_date = datetime.strptime(end_date, "%Y-%m-%d").replace(
                    hour=23,
                    minute=59,
                    second=59
                )
                incomes = incomes.filter(transaction_date__lte=end_date)

            serializer = SIncomeSerializer(incomes, many=True)

            return Response(serializer.data, status=200)

        except Invoice.DoesNotExist:
            return Response(
                {"error": "Invoice not found"},
                status=404
            )

        except ValueError:
            return Response(
                {"error": "Date format should be YYYY-MM-DD"},
                status=400
            )

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )


class CreateExpense(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def post(self, request):
        try:
            serializer = ExpenseSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            expense = Expense(
                expenseid=f"EXP-{uuid4().hex[:8].upper()}",
                userid=request.user,
                category=data["category"],
                amount=data["amount"],
                description=data.get("description", ""),
                expense_date=data["expense_date"],
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            expense.save()
            return Response(
                {"success": "Expense recorded successfully"},
                status=201
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class ListAllExpenses(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]
    def get(self, request):
        try:
            expenses = Expense.objects.filter(userid=request.user)
            serializer = SExpenseSerializer(expenses, many=True)
            return Response(serializer.data, status=200)
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class UpdateExpense(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def put(self, request, expenseid):
        try:
            serializer = ExpenseSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            expense = Expense.objects.get(
                expenseid=expenseid,
                userid=request.user
            )
            expense.category = data["category"]
            expense.amount = data["amount"]
            expense.description = data.get("description", "")
            expense.expense_date = data["expense_date"]
            expense.updated_at = datetime.utcnow()
            expense.save()
            return Response(
                {"success": "Expense updated successfully"},
                status=200
            )
        except Expense.DoesNotExist:
            return Response(
                {"error": "Expense not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class DeleteExpense(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def delete(self, request, expenseid):
        try:
            expense = Expense.objects.get(
                expenseid=expenseid,
                userid=request.user
            )
            expense.delete()
            return Response(
                {"success": "Expense deleted successfully"},
                status=200
            )
        except Expense.DoesNotExist:
            return Response(
                {"error": "Expense not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class SearchExpense(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            expenseid = request.GET.get("expenseid")
            category = request.GET.get("category")
            start_date = request.GET.get("start_date")
            end_date = request.GET.get("end_date")

            expenses = Expense.objects.filter(userid=request.user)

            # Filter by Expense ID
            if expenseid:
                expenses = expenses.filter(expenseid__icontains=expenseid)

            # Filter by Category
            if category:
                expenses = expenses.filter(category__icontains=category)

            # Filter by Start Date
            if start_date:
                start_date = datetime.strptime(start_date, "%Y-%m-%d")
                expenses = expenses.filter(expense_date__gte=start_date)

            # Filter by End Date
            if end_date:
                end_date = datetime.strptime(end_date, "%Y-%m-%d").replace(
                    hour=23,
                    minute=59,
                    second=59
                )
                expenses = expenses.filter(expense_date__lte=end_date)
            serializer = SExpenseSerializer(expenses, many=True)
            return Response(serializer.data, status=200)
        except ValueError:
            return Response(
                {"error": "Date format should be YYYY-MM-DD"},
                status=400
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class CreateVendor(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def post(self, request):
        try:
            serializer = VendorSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            vendor = Vendor(
                vendorid=f"VEND-{uuid4().hex[:8].upper()}",
                userid=request.user,
                business_name=data["business_name"],
                contact_person=data.get("contact_person", ""),
                email=data.get("email", ""),
                phone=data.get("phone", ""),
                address=data.get("address", ""),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            vendor.save()
            return Response(
                {"success": "Vendor created successfully"},
                status=201
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class ListAllVendors(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            vendors = Vendor.objects.filter(userid=request.user)
            serializer = VendorSerializer(vendors, many=True)
            return Response(serializer.data, status=200)
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class UpdateVendor(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def put(self, request, vendorid):
        try:
            serializer = VendorSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            data = serializer.validated_data

            vendor = Vendor.objects.get(
                vendorid=vendorid,
                userid=request.user
            )

            vendor.business_name = data["business_name"]
            vendor.contact_person = data.get("contact_person", "")
            vendor.email = data.get("email", "")
            vendor.phone = data.get("phone", "")
            vendor.address = data.get("address", "")
            vendor.updated_at = datetime.utcnow()
            vendor.save()
            return Response(
                {"success": "Vendor updated successfully"},
                status=200
            )

        except Vendor.DoesNotExist:
            return Response(
                {"error": "Vendor not found"},
                status=404
            )

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class DeleteVendor(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [
        IsAuthenticated,
        HasActiveSubscription
    ]
    def delete(self, request, vendorid):
        try:
            vendor = Vendor.objects.get(
                vendorid=vendorid,
                userid=request.user
            )
            vendor.delete()
            return Response(
                {"success": "Vendor deleted successfully"},
                status=200
            )
        except Vendor.DoesNotExist:
            return Response(
                {"error": "Vendor not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )
            
class SearchVendor(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]
    def get(self, request):
        try:
            vendorid = request.GET.get("vendorid")
            business_name = request.GET.get("business_name")
            contact_person = request.GET.get("contact_person")
            vendors = Vendor.objects.filter(userid=request.user)
            if vendorid:
                vendors = vendors.filter(vendorid__icontains=vendorid)

            if business_name:
                vendors = vendors.filter(
                    business_name__icontains=business_name
                )
            if contact_person:
                vendors = vendors.filter(
                    contact_person__icontains=contact_person
                )
            serializer = VendorSerializer(vendors, many=True)

            return Response(serializer.data, status=200)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )


class CreatePlan(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]
    def post(self, request):
        try:
            serializer = PlanSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            validated_data = serializer.validated_data
            plan = Plan(
                planid=f"PLAN-{uuid4().hex[:6].upper()}",
                name=validated_data["name"],
                price=validated_data["price"],
                billing_cycle=validated_data["billing_cycle"],
                max_customers=validated_data["max_customers"],
                max_invoices=validated_data["max_invoices"],
                max_users=validated_data["max_users"],
                active=validated_data["active"],
                created_at=datetime.utcnow()
            )
            plan.save()
            return Response(
                {"success": "Plan created successfully"},
                status=201
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )


class UpdatePlan(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]
    def put(self, request, planid):
        try:
            serializer = PlanSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            validated_data = serializer.validated_data
            plan = Plan.objects.get(planid=planid)
            plan.name = validated_data["name"]
            plan.price = validated_data["price"]
            plan.billing_cycle = validated_data["billing_cycle"]
            plan.max_customers = validated_data["max_customers"]
            plan.max_invoices = validated_data["max_invoices"]
            plan.max_users = validated_data["max_users"]
            plan.active = validated_data["active"]
            plan.save()
            return Response(
                {"success": "Plan updated successfully"},
                status=200
            )
        except Plan.DoesNotExist:
            return Response(
                {"error": "Plan not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )

class DeletePlan(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]
    def delete(self, request, planid):
        try:
            plan = Plan.objects.get(planid=planid)
            plan.delete()
            return Response(
                {"success": "Plan deleted successfully"},
                status=200
            )
        except Plan.DoesNotExist:
            return Response(
                {"error": "Plan not found"},
                status=404
            )
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=400
            )


class CreateSubscription(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            serializer = CreateSubscriptionSerializer(
                data=request.data
            )
            serializer.is_valid(raise_exception=True)
            validated_data = serializer.validated_data
            plan = Plan.objects.get(
                planid=validated_data["planid"],
                active=True
            )
            # Check if user already has an active subscription
            existing_subscription = Subscription.objects(
                userid=request.user,
                status="active"
            ).first()
            if existing_subscription:
                return Response(
                    {
                        "error": "You already have an active subscription. Use the else upgrade or renew your subscription ."
                    },
                    status=400
                )
            start_date = datetime.utcnow()
            if plan.billing_cycle == "monthly":
                end_date = start_date + timedelta(days=30)
            else:
                end_date = start_date + timedelta(days=365)
            subscription = Subscription(
                subscriptionid=f"SUB-{uuid4().hex[:8].upper()}",
                userid=request.user,
                planid=plan,
                status="active",
                start_date=start_date,
                end_date=end_date,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            subscription.save()
            return Response(
                {
                    "success": "Subscription created successfully"
                },
                status=201
            )
        except Plan.DoesNotExist:
            return Response(
                {
                    "error": "Plan not found"
                },
                status=404)
        except Exception as e:
            return Response({
                    "error": str(e)
                },
                status=400
            )

class GetSubscription(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            subscription = Subscription.objects.get(
                userid=request.user,
                status="active"
            )

            plan = subscription.planid

            # Calculate remaining days
            now = datetime.utcnow()
            days_remaining = max(
                0,
                (subscription.end_date - now).days
            )

            customer_count = Customer.objects.filter(
                userid=request.user
            ).count()

            invoice_count = Invoice.objects.filter(
                userid=request.user
            ).count()

            response = {
                "subscriptionid": subscription.subscriptionid,
                "planid": plan.planid,
                "plan_name": plan.name,
                "price": plan.price,
                "billing_cycle": plan.billing_cycle,
                "status": subscription.status,
                "start_date": subscription.start_date,
                "end_date": subscription.end_date,
                "days_remaining": days_remaining,

                "max_customers": plan.max_customers,
                "max_invoices": plan.max_invoices,
                "max_users": plan.max_users,

                "customers_used": customer_count,
                "customers_remaining": (
                    -1 if plan.max_customers == -1
                    else max(0, plan.max_customers - customer_count)
                ),

                "invoices_used": invoice_count,
                "invoices_remaining": (
                    -1 if plan.max_invoices == -1
                    else max(0, plan.max_invoices - invoice_count)
                )
            }
            return Response(response, status=200)
        except Subscription.DoesNotExist:
            return Response(
                {
                    "error": "No active subscription found."
                },
                status=404
            )

        except Exception as e:
            return Response(
                {
                    "error": str(e)
                },
                status=400
            )


class UpdateSubscription(APIView):
    authentication_classes = [MongoJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def put(self, request):

        try:

            serializer = UpdateSubscriptionSerializer(
                data=request.data
            )

            serializer.is_valid(raise_exception=True)

            validated_data = serializer.validated_data

            subscription = Subscription.objects.get(
                userid=request.user
            )

            new_plan = Plan.objects.get(
                planid=validated_data["planid"],
                active=True
            )

            now = datetime.utcnow()

            # ------------------------------
            # RENEW SAME PLAN
            # ------------------------------
            if subscription.planid.planid == new_plan.planid:

                if subscription.end_date > now:

                    # Extend from current expiry
                    if new_plan.billing_cycle == "monthly":
                        subscription.end_date += timedelta(days=30)
                    else:
                        subscription.end_date += timedelta(days=365)

                else:

                    # Subscription already expired
                    subscription.start_date = now

                    if new_plan.billing_cycle == "monthly":
                        subscription.end_date = now + timedelta(days=30)
                    else:
                        subscription.end_date = now + timedelta(days=365)

                subscription.status = "active"
                subscription.updated_at = now
                subscription.save()

                return Response(
                    {
                        "success": "Subscription renewed successfully."
                    },
                    status=200
                )

            # ------------------------------
            # UPGRADE / DOWNGRADE
            # ------------------------------

            subscription.previous_plan = subscription.planid
            subscription.planid = new_plan
            subscription.status = "active"

            # Restart billing cycle
            subscription.start_date = now

            if new_plan.billing_cycle == "monthly":
                subscription.end_date = now + timedelta(days=30)
            else:
                subscription.end_date = now + timedelta(days=365)

            subscription.updated_at = now

            subscription.save()

            return Response(
                {
                    "success": "Subscription upgraded successfully."
                },
                status=200
            )

        except Subscription.DoesNotExist:

            return Response(
                {
                    "error": "Subscription not found."
                },
                status=404
            )

        except Plan.DoesNotExist:

            return Response(
                {
                    "error": "Plan not found."
                },
                status=404
            )

        except Exception as e:

            return Response(
                {
                    "error": str(e)
                },
                status=400
            )
