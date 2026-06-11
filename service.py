from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_game_sessions(
    request: Request,
    db: Session,
):

    query = db.query(models.GameSessions)

    game_sessions_all = query.all()
    game_sessions_all = (
        [new_data.to_dict() for new_data in game_sessions_all]
        if game_sessions_all
        else game_sessions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_sessions_all": game_sessions_all},
    }
    return res


async def get_game_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GameSessions)
    query = query.filter(and_(models.GameSessions.id == id))

    game_sessions_one = query.first()

    game_sessions_one = (
        (
            game_sessions_one.to_dict()
            if hasattr(game_sessions_one, "to_dict")
            else vars(game_sessions_one)
        )
        if game_sessions_one
        else game_sessions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_sessions_one": game_sessions_one},
    }
    return res


async def post_game_sessions(
    request: Request,
    db: Session,
    raw_data: schemas.PostGameSessions,
):
    room_id: Union[int, float] = raw_data.room_id
    clue_giver_profile_id: Union[int, float] = raw_data.clue_giver_profile_id
    secret_word: str = raw_data.secret_word
    word_category: str = raw_data.word_category
    round_number: Union[int, float] = raw_data.round_number
    started_at_dt: str = convert_to_datetime(raw_data.started_at_dt)
    ended_at_dt: str = convert_to_datetime(raw_data.ended_at_dt)
    winner_player_id: Union[int, float] = raw_data.winner_player_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "room_id": room_id,
        "ended_at_dt": ended_at_dt,
        "secret_word": secret_word,
        "round_number": round_number,
        "created_at_dt": created_at_dt,
        "started_at_dt": started_at_dt,
        "word_category": word_category,
        "winner_player_id": winner_player_id,
        "clue_giver_profile_id": clue_giver_profile_id,
    }
    new_game_sessions = models.GameSessions(**record_to_be_added)
    db.add(new_game_sessions)
    db.commit()
    db.refresh(new_game_sessions)
    game_sessions_inserted_record = new_game_sessions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_sessions_inserted_record": game_sessions_inserted_record},
    }
    return res


async def put_game_sessions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGameSessionsId,
):
    id: str = raw_data.id
    room_id: Union[int, float] = raw_data.room_id
    clue_giver_profile_id: Union[int, float] = raw_data.clue_giver_profile_id
    secret_word: str = raw_data.secret_word
    word_category: str = raw_data.word_category
    round_number: Union[int, float] = raw_data.round_number
    started_at_dt: str = convert_to_datetime(raw_data.started_at_dt)
    ended_at_dt: str = convert_to_datetime(raw_data.ended_at_dt)
    winner_player_id: Union[int, float] = raw_data.winner_player_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.GameSessions)
    query = query.filter(and_(models.GameSessions.id == id))
    game_sessions_edited_record = query.first()

    if game_sessions_edited_record:
        for key, value in {
            "id": id,
            "room_id": room_id,
            "ended_at_dt": ended_at_dt,
            "secret_word": secret_word,
            "round_number": round_number,
            "created_at_dt": created_at_dt,
            "started_at_dt": started_at_dt,
            "word_category": word_category,
            "winner_player_id": winner_player_id,
            "clue_giver_profile_id": clue_giver_profile_id,
        }.items():
            setattr(game_sessions_edited_record, key, value)

        db.commit()

        db.refresh(game_sessions_edited_record)

        game_sessions_edited_record = (
            game_sessions_edited_record.to_dict()
            if hasattr(game_sessions_edited_record, "to_dict")
            else vars(game_sessions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_sessions_edited_record": game_sessions_edited_record},
    }
    return res


async def delete_game_sessions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.GameSessions)
    query = query.filter(and_(models.GameSessions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        game_sessions_deleted = record_to_delete.to_dict()
    else:
        game_sessions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"game_sessions_deleted": game_sessions_deleted},
    }
    return res


async def get_rooms(
    request: Request,
    db: Session,
):

    query = db.query(models.Rooms)

    rooms_all = query.all()
    rooms_all = (
        [new_data.to_dict() for new_data in rooms_all] if rooms_all else rooms_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"rooms_all": rooms_all},
    }
    return res


async def get_rooms_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Rooms)
    query = query.filter(and_(models.Rooms.id == id))

    rooms_one = query.first()

    rooms_one = (
        (rooms_one.to_dict() if hasattr(rooms_one, "to_dict") else vars(rooms_one))
        if rooms_one
        else rooms_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"rooms_one": rooms_one},
    }
    return res


async def post_rooms(
    request: Request,
    db: Session,
    raw_data: schemas.PostRooms,
):
    host_user_id: Union[int, float] = raw_data.host_user_id
    invite_code: str = raw_data.invite_code
    status: str = raw_data.status
    max_players: Union[int, float] = raw_data.max_players
    round_count: Union[int, float] = raw_data.round_count
    timer_seconds: Union[int, float] = raw_data.timer_seconds
    word_list_id: Union[int, float] = raw_data.word_list_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "status": status,
        "invite_code": invite_code,
        "max_players": max_players,
        "round_count": round_count,
        "host_user_id": host_user_id,
        "word_list_id": word_list_id,
        "created_at_dt": created_at_dt,
        "timer_seconds": timer_seconds,
    }
    new_rooms = models.Rooms(**record_to_be_added)
    db.add(new_rooms)
    db.commit()
    db.refresh(new_rooms)
    rooms_inserted_record = new_rooms.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"rooms_inserted_record": rooms_inserted_record},
    }
    return res


async def get_guesses(
    request: Request,
    db: Session,
):

    query = db.query(models.Guesses)

    guesses_all = query.all()
    guesses_all = (
        [new_data.to_dict() for new_data in guesses_all] if guesses_all else guesses_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_all": guesses_all},
    }
    return res


async def get_guesses_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Guesses)
    query = query.filter(and_(models.Guesses.id == id))

    guesses_one = query.first()

    guesses_one = (
        (
            guesses_one.to_dict()
            if hasattr(guesses_one, "to_dict")
            else vars(guesses_one)
        )
        if guesses_one
        else guesses_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_one": guesses_one},
    }
    return res


async def post_guesses(
    request: Request,
    db: Session,
    raw_data: schemas.PostGuesses,
):
    session_id: Union[int, float] = raw_data.session_id
    player_profile_id: Union[int, float] = raw_data.player_profile_id
    guess_text: str = raw_data.guess_text
    is_correct: Union[int, float] = raw_data.is_correct
    points_awarded: Union[int, float] = raw_data.points_awarded
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "guess_text": guess_text,
        "is_correct": is_correct,
        "session_id": session_id,
        "created_at_dt": created_at_dt,
        "points_awarded": points_awarded,
        "player_profile_id": player_profile_id,
    }
    new_guesses = models.Guesses(**record_to_be_added)
    db.add(new_guesses)
    db.commit()
    db.refresh(new_guesses)
    guesses_inserted_record = new_guesses.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_inserted_record": guesses_inserted_record},
    }
    return res


async def put_guesses_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutGuessesId,
):
    id: str = raw_data.id
    session_id: Union[int, float] = raw_data.session_id
    player_profile_id: Union[int, float] = raw_data.player_profile_id
    guess_text: str = raw_data.guess_text
    is_correct: Union[int, float] = raw_data.is_correct
    points_awarded: Union[int, float] = raw_data.points_awarded
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Guesses)
    query = query.filter(and_(models.Guesses.id == id))
    guesses_edited_record = query.first()

    if guesses_edited_record:
        for key, value in {
            "id": id,
            "guess_text": guess_text,
            "is_correct": is_correct,
            "session_id": session_id,
            "created_at_dt": created_at_dt,
            "points_awarded": points_awarded,
            "player_profile_id": player_profile_id,
        }.items():
            setattr(guesses_edited_record, key, value)

        db.commit()

        db.refresh(guesses_edited_record)

        guesses_edited_record = (
            guesses_edited_record.to_dict()
            if hasattr(guesses_edited_record, "to_dict")
            else vars(guesses_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_edited_record": guesses_edited_record},
    }
    return res


async def get_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.Profiles)

    profiles_all = query.all()
    profiles_all = (
        [new_data.to_dict() for new_data in profiles_all]
        if profiles_all
        else profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_all": profiles_all},
    }
    return res


async def get_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    profiles_one = query.first()

    profiles_one = (
        (
            profiles_one.to_dict()
            if hasattr(profiles_one, "to_dict")
            else vars(profiles_one)
        )
        if profiles_one
        else profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_one": profiles_one},
    }
    return res


async def post_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    username: str = raw_data.username
    avatar: str = raw_data.avatar
    is_guest: Union[int, float] = raw_data.is_guest
    total_games: Union[int, float] = raw_data.total_games
    total_wins: Union[int, float] = raw_data.total_wins
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "avatar": avatar,
        "user_id": user_id,
        "is_guest": is_guest,
        "username": username,
        "total_wins": total_wins,
        "total_games": total_games,
        "created_at_dt": created_at_dt,
    }
    new_profiles = models.Profiles(**record_to_be_added)
    db.add(new_profiles)
    db.commit()
    db.refresh(new_profiles)
    profiles_inserted_record = new_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_inserted_record": profiles_inserted_record},
    }
    return res


async def put_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    username: str = raw_data.username
    avatar: str = raw_data.avatar
    is_guest: Union[int, float] = raw_data.is_guest
    total_games: Union[int, float] = raw_data.total_games
    total_wins: Union[int, float] = raw_data.total_wins
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))
    profiles_edited_record = query.first()

    if profiles_edited_record:
        for key, value in {
            "id": id,
            "avatar": avatar,
            "user_id": user_id,
            "is_guest": is_guest,
            "username": username,
            "total_wins": total_wins,
            "total_games": total_games,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(profiles_edited_record, key, value)

        db.commit()

        db.refresh(profiles_edited_record)

        profiles_edited_record = (
            profiles_edited_record.to_dict()
            if hasattr(profiles_edited_record, "to_dict")
            else vars(profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_edited_record": profiles_edited_record},
    }
    return res


async def delete_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        profiles_deleted = record_to_delete.to_dict()
    else:
        profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_deleted": profiles_deleted},
    }
    return res


async def delete_guesses_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Guesses)
    query = query.filter(and_(models.Guesses.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        guesses_deleted = record_to_delete.to_dict()
    else:
        guesses_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"guesses_deleted": guesses_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """2wfTc7blDLI0Cnop1x2u8S4rTfqnRFxvKMjx2-sDHtc="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def put_rooms_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutRoomsId,
):
    id: str = raw_data.id
    host_user_id: Union[int, float] = raw_data.host_user_id
    invite_code: str = raw_data.invite_code
    status: str = raw_data.status
    max_players: Union[int, float] = raw_data.max_players
    round_count: Union[int, float] = raw_data.round_count
    timer_seconds: Union[int, float] = raw_data.timer_seconds
    word_list_id: Union[int, float] = raw_data.word_list_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Rooms)
    query = query.filter(and_(models.Rooms.id == id))
    rooms_edited_record = query.first()

    if rooms_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "invite_code": invite_code,
            "max_players": max_players,
            "round_count": round_count,
            "host_user_id": host_user_id,
            "word_list_id": word_list_id,
            "created_at_dt": created_at_dt,
            "timer_seconds": timer_seconds,
        }.items():
            setattr(rooms_edited_record, key, value)

        db.commit()

        db.refresh(rooms_edited_record)

        rooms_edited_record = (
            rooms_edited_record.to_dict()
            if hasattr(rooms_edited_record, "to_dict")
            else vars(rooms_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"rooms_edited_record": rooms_edited_record},
    }
    return res


async def delete_rooms_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Rooms)
    query = query.filter(and_(models.Rooms.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        rooms_deleted = record_to_delete.to_dict()
    else:
        rooms_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"rooms_deleted": rooms_deleted},
    }
    return res


async def get_word_lists(
    request: Request,
    db: Session,
):

    query = db.query(models.WordLists)

    word_lists_all = query.all()
    word_lists_all = (
        [new_data.to_dict() for new_data in word_lists_all]
        if word_lists_all
        else word_lists_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"word_lists_all": word_lists_all},
    }
    return res


async def get_word_lists_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WordLists)
    query = query.filter(and_(models.WordLists.id == id))

    word_lists_one = query.first()

    word_lists_one = (
        (
            word_lists_one.to_dict()
            if hasattr(word_lists_one, "to_dict")
            else vars(word_lists_one)
        )
        if word_lists_one
        else word_lists_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"word_lists_one": word_lists_one},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    is_verified: Union[int, float] = raw_data.is_verified
    last_login_dt: str = convert_to_datetime(raw_data.last_login_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "is_verified": is_verified,
        "created_at_dt": created_at_dt,
        "last_login_dt": last_login_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    is_verified: Union[int, float] = raw_data.is_verified
    last_login_dt: str = convert_to_datetime(raw_data.last_login_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "is_verified": is_verified,
            "created_at_dt": created_at_dt,
            "last_login_dt": last_login_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def post_word_lists(
    request: Request,
    db: Session,
    raw_data: schemas.PostWordLists,
):
    owner_profile_id: Union[int, float] = raw_data.owner_profile_id
    list_name: str = raw_data.list_name
    category_tag: str = raw_data.category_tag
    words: str = raw_data.words
    is_public: Union[int, float] = raw_data.is_public
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "words": words,
        "is_public": is_public,
        "list_name": list_name,
        "category_tag": category_tag,
        "created_at_dt": created_at_dt,
        "owner_profile_id": owner_profile_id,
    }
    new_word_lists = models.WordLists(**record_to_be_added)
    db.add(new_word_lists)
    db.commit()
    db.refresh(new_word_lists)
    word_lists_inserted_record = new_word_lists.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"word_lists_inserted_record": word_lists_inserted_record},
    }
    return res


async def put_word_lists_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutWordListsId,
):
    id: str = raw_data.id
    owner_profile_id: Union[int, float] = raw_data.owner_profile_id
    list_name: str = raw_data.list_name
    category_tag: str = raw_data.category_tag
    words: str = raw_data.words
    is_public: Union[int, float] = raw_data.is_public
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.WordLists)
    query = query.filter(and_(models.WordLists.id == id))
    word_lists_edited_record = query.first()

    if word_lists_edited_record:
        for key, value in {
            "id": id,
            "words": words,
            "is_public": is_public,
            "list_name": list_name,
            "category_tag": category_tag,
            "created_at_dt": created_at_dt,
            "owner_profile_id": owner_profile_id,
        }.items():
            setattr(word_lists_edited_record, key, value)

        db.commit()

        db.refresh(word_lists_edited_record)

        word_lists_edited_record = (
            word_lists_edited_record.to_dict()
            if hasattr(word_lists_edited_record, "to_dict")
            else vars(word_lists_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"word_lists_edited_record": word_lists_edited_record},
    }
    return res


async def delete_word_lists_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.WordLists)
    query = query.filter(and_(models.WordLists.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        word_lists_deleted = record_to_delete.to_dict()
    else:
        word_lists_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"word_lists_deleted": word_lists_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJrZXNoYXYuc2hhcm1hQG5vdm9zdGFjay5jb20iLCAidXNlcl9pZCI6ICI0NGFjNTA2NmRiODE0ZWZjYmI2ZDJlZDY1ZDRiYjk2OCIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICI0NGFjNTA2NmRiODE0ZWZjYmI2ZDJlZDY1ZDRiYjk2OCIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4MTc5MDYyOSwgImV4cGlyeV90aW1lIjogMTc4MTc5MDYyOX2ueiKYWuZ_E91Idzqdzj770-Hm0s2CfzEJyooT7NLVRSzmxYPWtYerJ48gz5LANzDXSQB5mRs02nq06hvx-gkF",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api-release.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_8c656bdaa9b64db5bebfe86b06f7a57e",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """2wfTc7blDLI0Cnop1x2u8S4rTfqnRFxvKMjx2-sDHtc="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """2wfTc7blDLI0Cnop1x2u8S4rTfqnRFxvKMjx2-sDHtc=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res
