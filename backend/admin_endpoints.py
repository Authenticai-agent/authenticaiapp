"""
Supabase Admin Management Endpoints
For user management, payment handling, and database operations
"""

from fastapi import FastAPI, Query, HTTPException, Depends
from typing import Dict, Any, List, Optional
import os
from datetime import datetime, timedelta, timezone
from supabase import create_client, Client
import logging
from routers.admin import require_admin
from utils.errors import public_error

logger = logging.getLogger(__name__)

# Initialize Supabase client
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")  # Use service role key for admin operations
supabase: Optional[Client] = None

if SUPABASE_URL and SUPABASE_KEY:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
else:
    supabase = None
    logger.warning("Supabase credentials not configured")

def create_admin_endpoints(app: FastAPI):
    """Add admin endpoints to the main FastAPI app. Every route requires an admin login (require_admin)."""
    
    @app.get("/api/v1/admin/users")
    async def list_all_users(limit: int = Query(100, description="Number of users to return"), _admin=Depends(require_admin)):
        """List all users from custom users table with subscription status"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # App accounts live in public.users (auth.users is not reachable through the REST API)
            users_response = supabase.table('users').select("*").limit(limit).execute()
            users = users_response.data or []
            table_type = "custom_users_table"
            
            # Standardize user data format
            users_with_emails = []
            for user in users:
                user_data = {
                    "id": user.get("id") or user.get("uid"),
                    "email": user.get("email"),
                    "username": user.get("username"),
                    "full_name": user.get("full_name") or user.get("name"),
                    "created_at": user.get("created_at"),
                    "email_confirmed_at": user.get("email_confirmed_at"),
                    'last_sign_in_at': user.get("last_sign_in_at"),
                    "is_active": user.get("active", True),
                    "verified": user.get("verified", False),
                    "subscription_status": user.get("subscription_status", "inactive"),
                    "role": user.get("role", "user")
                }
                users_with_emails.append(user_data)
            
            return {
                "users": users_with_emails,
                "total_count": len(users_with_emails),
                "table_type": table_type,
                "context": "custom_user_management",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch users: {e}")
            return {"error": f"Failed to fetch users: {public_error(e)}"}

    @app.post("/api/v1/admin/users/{user_id}/reset-password")
    async def reset_user_password(user_id: str, _admin=Depends(require_admin)):
        """Reset password for a specific user"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Get user email
            user_response = supabase.auth.admin.get_user(user_id)
            user_email = user_response.user.email
            
            # Send password reset email
            password_reset_response = supabase.auth.reset_password_email(user_email)
            
            return {
                "success": True,
                "message": f"Password reset email sent to {user_email}",
                "user_id": user_id,
                "action_required": "user_check_email",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Password reset failed for user {user_id}: {e}")
            return {"error": f"Password reset failed: {public_error(e)}"}

    @app.post("/api/v1/admin/users/reset-password-by-email")
    async def reset_password_by_email(email: str, _admin=Depends(require_admin)):
        """Reset password using email address"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Send password reset email
            password_reset_response = supabase.auth.reset_password_email(email)
            
            return {
                "success": True,
                "message": f"Password reset email sent to {email}",
                "action_required": "user_check_email",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Password reset failed for email {email}: {e}")
            return {"error": f"Password reset failed: {public_error(e)}"}

    @app.get("/api/v1/admin/users/{user_id}")
    async def get_user_details(user_id: str, _admin=Depends(require_admin)):
        """Get detailed information about a specific user"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Get user details
            user_response = supabase.auth.admin.get_user(user_id)
            user = user_response.user
            
            # Get user's payments (if payments table exists)
            try:
                payments_response = supabase.table('payments').select("*").eq("user_id", user_id).execute()
                payments = payments_response.data
            except:
                payments = []
            
            user_details = {
                "id": user.id,
                "email": user.email,
                "created_at": user.created_at,
                "email_confirmed_at": user.email_confirmed_at,
                "last_sign_in_at": user.last_sign_in_at,
                "is_active": user.email_confirmed_at is not None,
                "metadata": user.user_metadata,
                "app_metadata": user.app_metadata,
                "payments": payments,
                "payment_count": len(payments),
                "total_spent": sum(p.get("amount", 0) for p in payments if p.get("status") == "completed")
            }
            
            return {
                "user": user_details,
                "context": "user_details",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get user details for {user_id}: {e}")
            return {"error": f"Failed to get user details: {public_error(e)}"}

    @app.delete("/api/v1/admin/users/{user_id}")
    async def delete_custom_user(user_id: str, _admin=Depends(require_admin)):
        """Delete a user from custom users table"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Try to delete from custom users table first
            try:
                delete_response = supabase.table('users').delete().eq('id', user_id).execute()
                table_type = "custom_users_table"
                action = "Hard deleted from custom users table"
            except:
                # Fallback to soft delete (mark as inactive)
                delete_response = supabase.table('users').update({
                    'active': False,
                    'deleted_at': datetime.utcnow().isoformat()
                }).eq('id', user_id).execute()
                table_type = "custom_users_table"
                action = "Soft deleted (marked inactive)"
            
            return {
                "success": True,
                "message": f"User {user_id} has been {action.lower()}",
                "action": action,
                "table_type": table_type,
                "user_id": user_id,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to delete user {user_id}: {e}")
            return {"error": f"Failed to delete user: {public_error(e)}"}

    @app.delete("/api/v1/admin/users/delete-by-email")
    async def delete_user_by_email(email: str = Query(..., description="User email to delete"), _admin=Depends(require_admin)):
        """Delete user by email from custom users table"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Delete by email from custom users table
            delete_response = supabase.table('users').delete().eq('email', email).execute()
            
            if delete_response.data:
                return {
                    "success": True,
                    "message": f"User with email {email} has been deleted",
                    "deleted_users": len(delete_response.data),
                    "action": "Hard deleted from custom users table",
                    "timestamp": datetime.utcnow().isoformat()
                }
            else:
                return {
                    "success": False,
                    "message": f"No user found with email {email}",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
        except Exception as e:
            logger.error(f"Failed to delete user by email {email}: {e}")
            return {"error": f"Failed to delete user by email: {public_error(e)}"}

    @app.post("/api/v1/admin/users/bulk-delete")
    async def bulk_delete_users(user_ids: List[str], _admin=Depends(require_admin)):
        """Delete multiple users from custom users table"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Bulk delete from custom users table
            delete_response = supabase.table('users').delete().in_('id', user_ids).execute()
            
            return {
                "success": True,
                "message": f"Deleted {len(delete_response.data)} users",
                "deleted_user_ids": user_ids,
                "actual_deleted_count": len(delete_response.data),
                "action": "Bulk deleted from custom users table",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to bulk delete users: {e}")
            return {"error": f"Failed to bulk delete users: {public_error(e)}"}

    @app.get("/api/v1/admin/payments")
    async def list_all_payments(limit: int = Query(50, description="Number of payments to return"), _admin=Depends(require_admin)):
        """List all payments with user information"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Get payments
            payments_response = supabase.table('payments').select("*, users(email)").limit(limit).order('created_at', desc=True).execute()
            payments = payments_response.data
            
            return {
                "payments": payments,
                "total_count": len(payments),
                "context": "payment_management",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch payments: {e}")
            return {"error": f"Failed to fetch payments: {public_error(e)}"}

    @app.post("/api/v1/admin/payments/{payment_id}/approve")
    async def manual_payment_approval(payment_id: str, _admin=Depends(require_admin)):
        """Manually approve a payment"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Update payment status
            update_response = supabase.table('payments').update({
                'status': 'completed',
                'paid_at': datetime.utcnow().isoformat(),
                'manually_approved': True
            }).eq('id', payment_id).execute()
            
            return {
                "success": True,
                "message": f"Payment {payment_id} manually approved",
                "payment_id": payment_id,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"[id to approve payment {payment_id}: {e}")
            return {"error": f"Failed to approve payment: {public_error(e)}"}

    @app.get("/api/v1/admin/analytics")
    async def get_admin_analytics(_admin=Depends(require_admin)):
        """Get comprehensive admin analytics"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Get analytics data (app accounts live in public.users)
            users_response = supabase.table('users').select("*").execute()
            users = users_response.data or []
            now = datetime.now(timezone.utc)

            def _ts(value):
                """Parse an ISO timestamp into an aware UTC datetime (None if missing/invalid)."""
                if not value:
                    return None
                try:
                    dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
                    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
                except ValueError:
                    return None

            def _since(items, field, days):
                cutoff = now - timedelta(days=days)
                return len([i for i in items if (_ts(i.get(field)) or cutoff) > cutoff])
            
            try:
                payments_response = supabase.table('payments').select("*").execute()
                payments = payments_response.data
            except:
                payments = []
            
            # Calculate metrics
            # public.users has no email confirmation column; count confirmed only if present
            active_users = len([u for u in users if u.get('email_confirmed_at', True)])
            new_users_month = _since(users, 'created_at', 30)
            
            total_revenue = sum(p.get('amount', 0) for p in payments if p.get('status') == 'completed')
            monthly_revenue = sum(p.get('amount', 0) for p in payments if p.get('status') == 'completed' and
                                (_ts(p.get('paid_at')) or now - timedelta(days=31)) > now - timedelta(days=30))
            
            analytics = {
                "overview": {
                    "total_users": len(users),
                    "active_users": active_users,
                    "new_users_this_month": new_users_month,
                    "verification_rate": (active_users / len(users) * 100) if users else 0
                },
                "revenue": {
                    "total_revenue": total_revenue,
                    "monthly_revenue": monthly_revenue,
                    "total_payments": len(payments),
                    "success_rate": len([p for p in payments if p.get('status') == 'completed']) / len(payments) if payments else 0
                },
                "user_growth": {
                    "new_users_today": _since(users, 'created_at', 1),
                    "new_users_week": _since(users, 'created_at', 7),
                    "new_users_month": new_users_month
                }
            }
            
            return {
                "analytics": analytics,
                "context": "admin_analytics",
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get analytics: {e}")
            return {"error": f"Failed to get analytics: {public_error(e)}"}

    @app.get("/api/v1/admin/database/health")
    async def check_database_health(_admin=Depends(require_admin)):
        """Check database connectivity and health"""
        try:
            if not supabase:
                return {"error": "Supabase not configured"}
            
            # Test database connection
            test_response = supabase.table('users').select("id", count="exact").limit(1).execute()
            
            return {
                "status": "healthy",
                "message": "Database connection successful",
                "user_count": test_response.count if hasattr(test_response, 'count') else 'unknown',
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "status": "unhealthy", 
                "error": f"Database connection failed: {public_error(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }

    logger.info("Admin endpoints registered successfully")
