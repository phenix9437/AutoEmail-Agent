"""
Authentication endpoints - Google OAuth2 flow.
"""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import httpx
import json

from app.api.deps import get_db
from app.services.auth_service import create_flow, SCOPES
from app.models.user import User
from app.core.config import settings
from app.utils.security import (
    create_access_token, 
    encrypt_token, 
    decrypt_token,
    generate_state_token
)
from app.schemas.auth import Token, GoogleAuthURL, AuthResponse, UserBasic

router = APIRouter()

# Store state tokens temporarily (in production, use Redis)
state_tokens = {}


@router.get("/login", response_model=GoogleAuthURL)
async def login():
    """
    Initiate Google OAuth2 login flow.
    Returns the authorization URL to redirect the user to.
    """
    flow = create_flow()
    state = generate_state_token()
    state_tokens[state] = True
    
    authorization_url, _ = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent',
        state=state
    )
    
    return GoogleAuthURL(url=authorization_url, state=state)


@router.get("/callback")
async def callback(
    request: Request,
    code: str,
    state: str = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle Google OAuth2 callback.
    Exchanges authorization code for tokens and creates/updates user.
    """
    # Verify state token (CSRF protection)
    if state and state not in state_tokens:
        raise HTTPException(status_code=400, detail="Invalid state token")
    
    if state:
        del state_tokens[state]
    
    flow = create_flow()
    
    try:
        # Exchange code for tokens
        flow.fetch_token(code=code)
        credentials = flow.credentials
        
        # Get user info from Google
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {credentials.token}"}
            )
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=400, 
                    detail="Failed to get user info from Google"
                )
            
            user_info = response.json()
        
        email = user_info.get("email")
        name = user_info.get("name")
        picture = user_info.get("picture")
        
        if not email:
            raise HTTPException(status_code=400, detail="Email not provided by Google")
        
        # Prepare token data for storage
        token_data = {
            "token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": list(credentials.scopes) if credentials.scopes else SCOPES
        }
        
        # Encrypt tokens before storage
        encrypted_token_data = encrypt_token(json.dumps(token_data))
        encrypted_refresh_token = encrypt_token(credentials.refresh_token) if credentials.refresh_token else None
        
        # Find or create user
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user:
            # Create new user
            user = User(
                email=email,
                name=name,
                picture=picture,
                oauth_token=encrypted_token_data,
                refresh_token=encrypted_refresh_token,
                token_expiry=credentials.expiry
            )
            db.add(user)
        else:
            # Update existing user
            user.name = name
            user.picture = picture
            user.oauth_token = encrypted_token_data
            if credentials.refresh_token:
                user.refresh_token = encrypted_refresh_token
            user.token_expiry = credentials.expiry
        
        await db.commit()
        await db.refresh(user)
        
        # Create JWT access token
        access_token = create_access_token(
            data={"sub": str(user.id), "email": user.email}
        )
        
        # For API response
        return AuthResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserBasic(
                id=user.id,
                email=user.email,
                name=user.name,
                picture=user.picture
            )
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Authentication failed: {str(e)}")


@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token.
    """
    # Get current user from token (implementation depends on auth middleware)
    # For now, return placeholder
    raise HTTPException(status_code=501, detail="Token refresh not implemented yet")


@router.post("/logout")
async def logout(response: Response):
    """
    Logout user by clearing tokens.
    """
    # In a stateless JWT setup, logout is handled client-side
    # Server can optionally blacklist the token
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserBasic)
async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Get current authenticated user info.
    """
    # This would use the auth dependency to get current user
    # Placeholder for now
    raise HTTPException(status_code=501, detail="Not implemented yet")
