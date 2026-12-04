"""Swarm — обязательный фасад над WebRTC.

UI и прикладной код НЕ работают с RTCPeerConnection напрямую.
Все сетевые события публикуются в одну общую очередь для UI.
"""

import asyncio
import itertools
import uuid

from aiortc import (RTCConfiguration, RTCIceServer, RTCPeerConnection,
                    RTCSessionDescription)

from .events import post
from .protocol import TEXT, decode, encode
from .rooms import RoomBook, RoomError
from .tickets import decode_ticket, encode_ticket

CHANNEL_NAME = "govorilka"


class PeerHandle:
    def __init__(self, peer_id, room_id, pc):
        self.peer_id = peer_id
        self.room_id = room_id
        self.pc = pc
        self.channel = None

    def send_raw(self, raw):
        if self.channel is not None and self.channel.readyState == "open":
            self.channel.send(raw)


class Swarm:
    def __init__(self, ice_servers, events, book=None):
        self.ice_servers = ice_servers
        self.events = events
        self.book = book if book is not None else RoomBook()
        # inv_id -> handle: хост ждёт ответ по каждому выписанному приглашению
        self.pending = {}
        self._seq = itertools.count(1)
        self.swarm_id = uuid.uuid4().hex[:12]

    def _new_pc(self):
        servers = [
            RTCIceServer(
                urls=cfg["urls"],
                username=cfg.get("username"),
                credential=cfg.get("credential"),
            )
            for cfg in self.ice_servers
            if cfg.get("urls")
        ]
        return RTCPeerConnection(RTCConfiguration(servers))

    async def create_room(self):
        return self.book.create(is_host=True).room_id

    async def get_invitation(self, room_id):
        """Новое приглашение — на каждого гостя отдельно (SDP привязан к соединению)."""
        room = self.book.get(room_id)
        if room is None:
            raise RoomError(f"комната {room_id} не найдена")
        if not room.is_host:
            raise RoomError("приглашения создаёт только хост")
        pc = self._new_pc()
        inv_id = uuid.uuid4().hex[:12]
        handle = PeerHandle(peer_id=None, room_id=room_id, pc=pc)
        self._wire_pc(handle)
        channel = pc.createDataChannel(CHANNEL_NAME)
        self._wire_channel(handle, channel)
        offer = await pc.createOffer()
        await pc.setLocalDescription(offer)
        self.pending[inv_id] = handle
        return encode_ticket(
            {
                "v": 1,
                "kind": "invitation",
                "room_id": room_id,
                "inv": inv_id,
                "peer_id": self.swarm_id,
                "offer": {"type": "offer", "sdp": pc.localDescription.sdp},
            }
        )

    async def accept_invitation(self, ticket_raw):
        """Гость принимает приглашение: создаёт комнату и ответ для хоста."""
        t = decode_ticket(ticket_raw)
        if t is None or t.get("kind") != "invitation":
            raise ValueError("приглашение повреждено или скопировано не целиком")
        room = self.book.accept(t["room_id"], is_host=False)
        pc = self._new_pc()
        guest_peer_id = uuid.uuid4().hex[:12]
        handle = PeerHandle(peer_id=t["peer_id"], room_id=t["room_id"], pc=pc)
        room.add_peer(t["peer_id"], handle)
        self._wire_pc(handle)
        await pc.setRemoteDescription(
            RTCSessionDescription(sdp=t["offer"]["sdp"], type="offer")
        )
        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)
        return encode_ticket(
            {
                "v": 1,
                "kind": "answer",
                "room_id": t["room_id"],
                "inv": t["inv"],
                "peer_id": guest_peer_id,
                "answer": {"type": "answer", "sdp": pc.localDescription.sdp},
            }
        )

    async def add_answer(self, answer_raw):
        """Хост применяет ответ гостя — соединение собирается."""
        t = decode_ticket(answer_raw)
        if t is None or t.get("kind") != "answer":
            raise ValueError("ответ гостя повреждён или скопирован не целиком")
        handle = self.pending.pop(t.get("inv"), None)
        if handle is None:
            raise ValueError(
                "ответ не соответствует ни одному активному приглашению "
                "(уже использован или приглашение создано заново)"
            )
        room = self.book.get(handle.room_id)
        handle.peer_id = t["peer_id"]
        room.add_peer(handle.peer_id, handle)
        await handle.pc.setRemoteDescription(
            RTCSessionDescription(sdp=t["answer"]["sdp"], type="answer")
        )

    def broadcast(self, room_id, text):
        """Отправить текст всем участникам комнаты."""
        room = self.book.get(room_id)
        if room is None:
            raise RoomError(f"комната {room_id} не найдена")
        raw = encode(room_id, TEXT, next(self._seq), {"text": text})
        for handle in room.peers.values():
            handle.send_raw(raw)

    async def close_room(self, room_id):
        """Закрыть комнату: разорвать соединения и забыть её."""
        room = self.book.get(room_id)
        if room is None:
            raise RoomError(f"комната {room_id} не найдена")
        handles = list(room.peers.values()) + [
            h for h in self.pending.values() if h.room_id == room_id
        ]
        for inv_id, h in list(self.pending.items()):
            if h.room_id == room_id:
                self.pending.pop(inv_id, None)
        self.book.remove(room_id)
        for h in handles:
            try:
                await h.pc.close()
            except Exception:
                pass

    def route_incoming(self, handle, raw):
        """Входящее сообщение: проверка, доставка остальным, событие в UI."""
        msg = decode(raw)
        if msg is None or msg["room_id"] != handle.room_id:
            return
        if msg["type"] != TEXT:
            return  # файлы и служебные типы появятся на этапах 8-9
        text = msg["payload"].get("text")
        if not isinstance(text, str):
            return
        room = self.book.get(handle.room_id)
        if room is not None:
            for other in room.others(handle.peer_id):
                other.send_raw(raw)
        post(self.events, "text", room_id=handle.room_id,
             peer_id=handle.peer_id, text=text)

    def _wire_pc(self, handle):
        pc = handle.pc

        @pc.on("datachannel")
        def _on_datachannel(channel):
            handle.channel = channel
            self._wire_channel(handle, channel)

        @pc.on("connectionstatechange")
        def _on_state():
            post(self.events, "conn_state", room_id=handle.room_id,
                 peer_id=handle.peer_id, state=pc.connectionState)

    def _wire_channel(self, handle, channel):
        @channel.on("open")
        def _on_open():
            post(self.events, "peer_joined", room_id=handle.room_id,
                 peer_id=handle.peer_id)

        @channel.on("message")
        def _on_message(raw):
            self.route_incoming(handle, raw)
