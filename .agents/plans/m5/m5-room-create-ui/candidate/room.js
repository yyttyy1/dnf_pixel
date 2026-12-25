// Synchronous, in-memory fixture. Only display snapshots cross this boundary.
class RoomFailure extends Error {
  constructor(code, message) { super(message); this.code = code; }
}

class RoomFixture {
  #rooms = new Map();
  #sequence = 0;
  failNext = false;

  #snapshot(room) {
    const { password, ...fields } = room;
    return structuredClone({ ...fields, locked: Boolean(password) });
  }
  list() { return [...this.#rooms.values()].map(room => this.#snapshot(room)); }
  read(id) { return this.#snapshot(this.#get(id)); }
  #get(id) {
    const room = this.#rooms.get(id);
    if (!room) throw new RoomFailure('R06', '房间已关闭或不存在');
    return room;
  }
  #seat(playerId, character) {
    if (!character?.CharacterId || !character.Name || character.ClassId !== 'swordsman') {
      throw new RoomFailure('R19', '请先选择剑士角色');
    }
    return { playerId, CharacterId: character.CharacterId, Name: character.Name, ready: false };
  }
  #checkConnection() {
    if (this.failNext) {
      this.failNext = false;
      throw new RoomFailure('R09', '连接失败，请重试');
    }
  }
  #options({ name, password = '' }) {
    name = name.trim();
    if (!name) throw new RoomFailure('R01', '请输入房间名');
    if (!/^[\p{Script=Han}A-Za-z0-9 _-]{1,16}$/u.test(name)) {
      throw new RoomFailure('R02', '请用 1–16 个汉字、字母、数字、空格、短横线或下划线');
    }
    if (password && !/^[\x21-\x7e]{1,12}$/.test(password)) {
      throw new RoomFailure('R21', '密码限 1–12 位英文、数字或半角符号，不能有空格');
    }
    return { name, password };
  }
  #requireHost(room, actor) {
    if (room.hostId !== actor) throw new RoomFailure('R17', '仅房主可以操作');
  }
  #mutable(room) {
    if (room.started) throw new RoomFailure('R18', '房间已开始');
  }
  create(actor, character, options, id = `LAN-${String(++this.#sequence).padStart(4, '0')}`) {
    const fields = this.#options(options);
    if (this.#rooms.has(id)) throw new RoomFailure('R20', '房间编号冲突，请刷新列表');
    const seat = this.#seat(actor, character);
    this.#checkConnection();
    const room = { id, ...fields, hostId: actor, seats: [seat], started: false,
      modeId: 'lan', startNodeId: 'C1-01', maxPlayers: 2 };
    this.#rooms.set(id, room);
    return this.#snapshot(room);
  }
  join(id, actor, character, password = '') {
    const room = this.#get(id);
    this.#mutable(room);
    if (room.seats.some(s => s.playerId === actor)) throw new RoomFailure('R08', '你已在该房间中');
    if (room.seats.length >= room.maxPlayers) throw new RoomFailure('R07', '房间已满');
    if (room.password && !password) throw new RoomFailure('R04', '请输入房间密码');
    if (room.password && room.password !== password) throw new RoomFailure('R05', '密码错误，请重试');
    const seat = this.#seat(actor, character);
    this.#checkConnection();
    room.seats.push(seat);
    return this.#snapshot(room);
  }
  inviteDemoPeer(id, actor, character) {
    const room = this.#get(id);
    this.#requireHost(room, actor);
    return this.join(id, 'peer', character, room.password);
  }
  edit(id, actor, values) {
    const room = this.#get(id);
    this.#requireHost(room, actor);
    this.#mutable(room);
    const options = this.#options({ password: room.password, ...values });
    Object.assign(room, options);
    room.seats.forEach(s => { s.ready = false; });
    return this.#snapshot(room);
  }
  ready(id, actor, value) {
    const room = this.#get(id);
    this.#mutable(room);
    const seat = room.seats.find(s => s.playerId === actor);
    if (!seat) throw new RoomFailure('R06', '房间已关闭或不存在');
    seat.ready = value === true;
    return this.#snapshot(room);
  }
  start(id, actor) {
    const room = this.#get(id);
    this.#requireHost(room, actor);
    this.#mutable(room);
    if (room.seats.length !== 2) throw new RoomFailure('R11', '等待另一名玩家加入');
    if (!room.seats.every(s => s.ready)) throw new RoomFailure('R12', '双方准备后才能开始');
    room.started = true;
    return this.#snapshot(room);
  }
  leave(id, actor) {
    const room = this.#get(id);
    if (actor === room.hostId) {
      this.#rooms.delete(id);
      return { closed: true, code: 'R10', message: '房主已关闭房间' };
    }
    if (!room.seats.some(s => s.playerId === actor)) throw new RoomFailure('R06', '房间已关闭或不存在');
    room.seats = room.seats.filter(s => s.playerId !== actor);
    room.seats[0].ready = false;
    return { closed: false };
  }
}

if (typeof module === 'object') module.exports = { RoomFixture, RoomFailure };
