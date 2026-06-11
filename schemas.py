from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class GameSessions(BaseModel):
    room_id: int
    clue_giver_profile_id: int
    secret_word: str
    word_category: Optional[str]=None
    round_number: int
    started_at_dt: Optional[Any]=None
    ended_at_dt: Optional[Any]=None
    winner_player_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadGameSessions(BaseModel):
    room_id: int
    clue_giver_profile_id: int
    secret_word: str
    word_category: Optional[str]=None
    round_number: int
    started_at_dt: Optional[Any]=None
    ended_at_dt: Optional[Any]=None
    winner_player_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Guesses(BaseModel):
    session_id: int
    player_profile_id: int
    guess_text: str
    is_correct: Optional[Union[int, float]]=None
    points_awarded: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadGuesses(BaseModel):
    session_id: int
    player_profile_id: int
    guess_text: str
    is_correct: Optional[Union[int, float]]=None
    points_awarded: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Profiles(BaseModel):
    user_id: int
    username: str
    avatar: Optional[str]=None
    is_guest: Optional[Union[int, float]]=None
    total_games: Optional[Union[int, float]]=None
    total_wins: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadProfiles(BaseModel):
    user_id: int
    username: str
    avatar: Optional[str]=None
    is_guest: Optional[Union[int, float]]=None
    total_games: Optional[Union[int, float]]=None
    total_wins: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Rooms(BaseModel):
    host_user_id: int
    invite_code: str
    status: Optional[str]=None
    max_players: Optional[Union[int, float]]=None
    round_count: Optional[Union[int, float]]=None
    timer_seconds: Optional[Union[int, float]]=None
    word_list_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadRooms(BaseModel):
    host_user_id: int
    invite_code: str
    status: Optional[str]=None
    max_players: Optional[Union[int, float]]=None
    round_count: Optional[Union[int, float]]=None
    timer_seconds: Optional[Union[int, float]]=None
    word_list_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    is_verified: Optional[Union[int, float]]=None
    last_login_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    is_verified: Optional[Union[int, float]]=None
    last_login_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class WordLists(BaseModel):
    owner_profile_id: Optional[Union[int, float]]=None
    list_name: str
    category_tag: Optional[str]=None
    words: Optional[str]=None
    is_public: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadWordLists(BaseModel):
    owner_profile_id: Optional[Union[int, float]]=None
    list_name: str
    category_tag: Optional[str]=None
    words: Optional[str]=None
    is_public: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostGameSessions(BaseModel):
    room_id: Union[int, float] = Field(...)
    clue_giver_profile_id: Union[int, float] = Field(...)
    secret_word: str = Field(..., max_length=255)
    word_category: Optional[str]=None
    round_number: Union[int, float] = Field(...)
    started_at_dt: Optional[str]=None
    ended_at_dt: Optional[str]=None
    winner_player_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGameSessionsId(BaseModel):
    id: str = Field(..., max_length=100)
    room_id: Union[int, float] = Field(...)
    clue_giver_profile_id: Union[int, float] = Field(...)
    secret_word: str = Field(..., max_length=255)
    word_category: Optional[str]=None
    round_number: Union[int, float] = Field(...)
    started_at_dt: Optional[str]=None
    ended_at_dt: Optional[str]=None
    winner_player_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostRooms(BaseModel):
    host_user_id: Union[int, float] = Field(...)
    invite_code: str = Field(..., max_length=6)
    status: Optional[str]=None
    max_players: Optional[Union[int, float]]=None
    round_count: Optional[Union[int, float]]=None
    timer_seconds: Optional[Union[int, float]]=None
    word_list_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostGuesses(BaseModel):
    session_id: Union[int, float] = Field(...)
    player_profile_id: Union[int, float] = Field(...)
    guess_text: str = Field(..., max_length=255)
    is_correct: Optional[Union[int, float]]=None
    points_awarded: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutGuessesId(BaseModel):
    id: str = Field(..., max_length=100)
    session_id: Union[int, float] = Field(...)
    player_profile_id: Union[int, float] = Field(...)
    guess_text: str = Field(..., max_length=255)
    is_correct: Optional[Union[int, float]]=None
    points_awarded: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostProfiles(BaseModel):
    user_id: Union[int, float] = Field(...)
    username: str = Field(..., max_length=255)
    avatar: Optional[str]=None
    is_guest: Optional[Union[int, float]]=None
    total_games: Optional[Union[int, float]]=None
    total_wins: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Union[int, float] = Field(...)
    username: str = Field(..., max_length=255)
    avatar: Optional[str]=None
    is_guest: Optional[Union[int, float]]=None
    total_games: Optional[Union[int, float]]=None
    total_wins: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutRoomsId(BaseModel):
    id: str = Field(..., max_length=100)
    host_user_id: Union[int, float] = Field(...)
    invite_code: str = Field(..., max_length=6)
    status: Optional[str]=None
    max_players: Optional[Union[int, float]]=None
    round_count: Optional[Union[int, float]]=None
    timer_seconds: Optional[Union[int, float]]=None
    word_list_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    is_verified: Optional[Union[int, float]]=None
    last_login_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    is_verified: Optional[Union[int, float]]=None
    last_login_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostWordLists(BaseModel):
    owner_profile_id: Optional[Union[int, float]]=None
    list_name: str = Field(..., max_length=255)
    category_tag: Optional[str]=None
    words: Optional[str]=None
    is_public: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutWordListsId(BaseModel):
    id: str = Field(..., max_length=100)
    owner_profile_id: Optional[Union[int, float]]=None
    list_name: str = Field(..., max_length=255)
    category_tag: Optional[str]=None
    words: Optional[str]=None
    is_public: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetGameSessionsIdQueryParams(BaseModel):
    """Query parameter validation for get_game_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGameSessionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_game_sessions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetRoomsIdQueryParams(BaseModel):
    """Query parameter validation for get_rooms_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetGuessesIdQueryParams(BaseModel):
    """Query parameter validation for get_guesses_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteGuessesIdQueryParams(BaseModel):
    """Query parameter validation for delete_guesses_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteRoomsIdQueryParams(BaseModel):
    """Query parameter validation for delete_rooms_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetWordListsIdQueryParams(BaseModel):
    """Query parameter validation for get_word_lists_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteWordListsIdQueryParams(BaseModel):
    """Query parameter validation for delete_word_lists_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
