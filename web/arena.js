(() => {
  const root = document.getElementById('chain-ko-arena');
  const get = (selector) => root.querySelector(selector);
  const stage = get('[data-stage]');
  const ctx = stage.getContext('2d');

  function rect(g, color, x, y, w, h) {
    g.fillStyle = color;
    g.fillRect(x, y, w, h);
  }
  function blocks(g, group) {
    for (const item of group) rect(g, ...item);
  }
  function region(g, color, points) {
    g.fillStyle = color;
    g.beginPath();
    points.forEach(([x, y], index) => index ? g.lineTo(x, y) : g.moveTo(x, y));
    g.closePath();
    g.fill();
  }
  function paintStage(pose = {}) {
    rect(ctx, '#1f1c30', 0, 0, 208, 62);
    for (let x = 0; x < 208; x += 9) {
      const roof = 14 + (x * 7 % 17);
      rect(ctx, '#29243e', x, roof, 7, 42 - roof);
      for (let y = roof + 3; y < 36; y += 5) {
        if ((x + y) % 3) rect(ctx, '#514261', x + 2, y, 2, 1);
      }
    }
    region(ctx, '#53888730', [[22, 0], [30, 0], [103, 53], [10, 53]]);
    region(ctx, '#ab6caa33', [[180, 0], [187, 0], [203, 53], [101, 53]]);
    blocks(ctx, [
      ['#322a47', 0, 39, 208, 4], ['#514261', 0, 42, 208, 1],
      ['#1d1c31', 0, 43, 208, 19], ['#43374d', 0, 53, 208, 1],
      ['#3a3048', 0, 59, 208, 1], ['#d49b6640', 13, 42, 17, 1],
      ['#d49b6640', 86, 42, 36, 1], ['#d49b6640', 161, 42, 19, 1],
      ['#151522', 33, 50, 40, 3], ['#151522', 137, 50, 44, 3],
    ]);
    ctx.strokeStyle = '#463752';
    for (let x = 0; x < 236; x += 23) {
      ctx.beginPath();
      ctx.moveTo(104 + (x - 104) * .68, 44);
      ctx.lineTo(x, 62);
      ctx.stroke();
    }
    const fighter = [
      ['#12151e', 5, 9, 20, 27], ['#12151e', 3, 18, 25, 12], ['#12151e', 4, 32, 26, 9],
      ['#222640', 7, 31, 17, 6], ['#343556', 7, 35, 7, 5], ['#343556', 19, 35, 8, 5],
      ['#93e8cb', 6, 39, 8, 2], ['#93e8cb', 19, 39, 10, 2],
      ['#266e72', 7, 21, 17, 11], ['#43a38d', 10, 20, 13, 9], ['#7aeac6', 10, 20, 13, 2],
      ['#f9ba87', 9, 9, 14, 11], ['#ffd3a0', 15, 10, 8, 6], ['#eea272', 12, 16, 9, 4],
      ['#29273a', 7, 6, 13, 5], ['#42364b', 10, 4, 10, 4], ['#29273a', 6, 9, 4, 5],
      ['#b6f9d8', 8, 9, 15, 2], ['#70ceb6', 4, 10, 4, 2], ['#291d29', 19, 13, 2, 1],
      ['#6c3146', 2, 22, 7, 8], ['#e96b65', 3, 22, 6, 6], ['#ffb899', 4, 22, 5, 2],
      ['#6c3146', 23, 16, 11, 10], ['#e96b65', 24, 17, 9, 8], ['#ffb899', 26, 17, 5, 2],
      ['#d7edd1', 10, 30, 12, 1],
    ];
    const boss = [
      ['#221b31', 6, 5, 25, 32], ['#221b31', 1, 17, 34, 16],
      ['#302540', 8, 32, 8, 9], ['#302540', 21, 32, 9, 9],
      ['#8d7eaa', 6, 39, 10, 2], ['#8d7eaa', 21, 39, 11, 2],
      ['#584470', 6, 18, 25, 15], ['#7b6298', 8, 18, 21, 11], ['#a78abb', 9, 18, 20, 2],
      ['#a18ab5', 7, 5, 5, 7], ['#a18ab5', 25, 5, 5, 7],
      ['#66547f', 9, 8, 20, 11], ['#b7a1c6', 10, 8, 18, 2],
      ['#231d32', 9, 11, 19, 5], ['#ff84ae', 10, 12, 6, 2], ['#ff84ae', 20, 12, 6, 2],
      ['#ffe2ed', 10, 12, 2, 1], ['#ffe2ed', 20, 12, 2, 1],
      ['#4d3b62', 1, 20, 7, 12], ['#9677a6', 2, 20, 7, 6], ['#c6a5c5', 3, 20, 5, 2],
      ['#4d3b62', 29, 20, 7, 12], ['#9677a6', 28, 20, 7, 6],
      ['#38283f', 14, 23, 10, 8], ['#f893ae', 16, 24, 6, 5], ['#ffd8a3', 17, 24, 4, 2],
    ];
    ctx.save();
    ctx.translate(36 + (pose.youX ?? 0), 10 + (pose.youY ?? 0));
    blocks(ctx, fighter);
    ctx.restore();
    ctx.save();
    ctx.translate(138 + (pose.bossX ?? 0), 10 + (pose.bossY ?? 0));
    blocks(ctx, boss);
    ctx.restore();
    for (const center of [pose.youHit && 52, pose.bossHit && 157]) {
      if (!center) continue;
      for (const [x, y] of [[center - 17, 20], [center + 14, 26], [center, 8]]) {
        rect(ctx, '#ffcf81', x - 1, y, 3, 1);
        rect(ctx, '#ffcf81', x, y - 1, 1, 3);
      }
    }
  }
  function paintCard(selector, colors, marks) {
    const g = get(selector).getContext('2d');
    blocks(g, [
      [colors[0], 1, 0, 9, 13], [colors[1], 2, 1, 7, 11],
      [colors[0], 3, 2, 5, 1], [colors[0], 3, 10, 5, 1],
      ...marks.map((shape) => [colors[0], ...shape]),
    ]);
  }
  paintStage();
  paintCard('[data-book]', ['#8df5cd', '#365553'], [[4, 4, 1, 5], [5, 4, 2, 1], [5, 6, 2, 1]]);
  paintCard('[data-bolt]', ['#ddc2ff', '#604a72'], [[5, 4, 2, 1], [4, 5, 2, 1], [5, 6, 2, 1], [4, 7, 2, 2]]);

  const start = get('[data-start]');
  const gameMode = get('#game-mode');
  const roll = get('[data-roll]');
  const rollPrompt = get('[data-roll-prompt]');
  const resume = get('[data-continue]');
  const attack = get('[data-attack]');
  const input = get('#chain-arena-word');
  const wordCard = get('[data-word-card]');
  const wildCard = get('[data-wild]');
  const spell = get('[data-spell]');
  const cue = get('#chain-arena-cue');
  const hint = get('[data-hint]');
  const pass = get('[data-pass]');
  const notice = get('[data-notice]');
  const die = get('[data-die]');
  const moveBanner = get('[data-move-banner]');
  const youPop = get('[data-you-pop]');
  const bossPop = get('[data-boss-pop]');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const rack = get('[data-tiles]');
  const forecast = get('[data-forecast]');
  const pips = [[], [4], [0, 8], [0, 4, 8], [0, 2, 6, 8], [0, 2, 4, 6, 8], [0, 2, 3, 5, 6, 8]];
  const diePips = Array.from({length: 9}, () => document.createElement('span'));
  die.replaceChildren(...diePips);
  const continuations = {
    boss: {status: 'Boss thinking…', notice: 'The Scrambler is thinking…', retry: 'Continue boss turn'},
    recap: {status: 'Writing recap…', notice: 'The fight is over. Writing the recap…', retry: 'Finish recap'},
  };
  let game = null;
  let pending = false;
  let tileButtons = [];
  let pool = null;
  let shownMove = null;

  function setNotice(message, error = false) {
    notice.textContent = message;
    notice.classList.toggle('error', error);
  }

  function closeSpell() {
    spell.hidden = true;
    wordCard.setAttribute('aria-expanded', 'false');
  }

  function usedTiles(word) {
    const used = new Set();
    for (const letter of word) {
      const index = tileButtons.findIndex((tile, i) => tile.textContent === letter && !used.has(i));
      if (index === -1) return null;
      used.add(index);
    }
    return used;
  }

  function showWord() {
    const word = input.value;
    const used = usedTiles(word);
    const first = game.chain.at(-1).toUpperCase();
    const canAct = game.phase === 'act' && !pending;
    const ready = word.length >= 3 && word.startsWith(first) && used !== null;
    const fresh = game.phase === 'act' && game.last_roll?.tiles
      ? usedTiles(game.last_roll.tiles.toUpperCase())
      : null;
    tileButtons.forEach((tile, index) => {
      tile.disabled = !canAct;
      tile.setAttribute('aria-pressed', String(Boolean(used?.has(index))));
      tile.toggleAttribute('data-new', Boolean(fresh?.has(index)));
    });
    input.disabled = !canAct;
    attack.disabled = !canAct || !ready;
    if (game.phase !== 'act') forecast.textContent = 'Unused tiles carry over.';
    else if (!word) forecast.textContent = 'Start with ' + first + '.';
    else if (!word.startsWith(first)) forecast.textContent = 'Start with ' + first + ' to continue the chain.';
    else if (!used) forecast.textContent = 'Use each tile in your pool once.';
    else if (!ready) forecast.textContent = 'Use at least 3 letters.';
    else {
      const blocked = Math.min(game.boss.shield, word.length);
      const damage = Math.min(game.boss.hp, word.length - blocked);
      const shield = blocked ? ' · ' + blocked + ' blocked' : '';
      forecast.textContent = damage + ' damage' + shield + ' · Boss starts with ' + word.at(-1);
    }
  }

  function showPool(letters) {
    if (pool === letters) return;
    pool = letters;
    rack.replaceChildren();
    tileButtons = [...letters.toUpperCase()].map((letter, index) => {
      const tile = document.createElement('button');
      tile.type = 'button';
      tile.className = 'tile';
      tile.textContent = letter;
      tile.addEventListener('click', () => {
        const value = input.value;
        if (usedTiles(value)?.has(index)) {
          const at = value.lastIndexOf(letter);
          input.value = value.slice(0, at) + value.slice(at + 1);
        } else if (value.length < letters.length) {
          input.value = value + letter;
        }
        showWord();
      });
      rack.append(tile);
      return tile;
    });
    if (!tileButtons.length) rack.textContent = 'Your pool is empty.';
  }

  function showChain(word) {
    const last = document.createElement('b');
    const next = document.createElement('b');
    const arrow = document.createElement('i');
    last.textContent = next.textContent = word.at(-1).toUpperCase();
    arrow.textContent = '→';
    get('[data-chain]').replaceChildren(word.slice(0, -1).toUpperCase(), last, arrow, next, '…');
  }

  function showFighter(side, fighter) {
    get('[data-' + side + '-hp]').textContent = fighter.hp;
    get('[data-' + side + '-max-hp]').textContent = fighter.max_hp;
    get('[data-' + side + '-meter]').style.width = (fighter.hp / fighter.max_hp * 100) + '%';
    const statuses = [];
    if (fighter.shield) statuses.push('+' + fighter.shield + ' shield');
    if (fighter.stunned) statuses.push('Stunned');
    if (fighter.poison_turns) {
      statuses.push('Poison ' + fighter.poison_damage + ' HP/turn ×' + fighter.poison_turns);
    }
    get('[data-' + side + '-status]').textContent = statuses.join(' · ');
  }

  function showFace(face) {
    diePips.forEach((pip, index) => pip.classList.toggle('lit', pips[face].includes(index)));
  }

  function showRoll(draw) {
    showFace(draw?.roll ?? 5);
    roll.classList.toggle('card-roll', draw?.roll === 6);
    rollPrompt.hidden = Boolean(draw);
    rollPrompt.textContent = pending ? 'Rolling…' : 'Roll die';
    roll.setAttribute('aria-label', draw ? 'Rolled ' + draw.roll : rollPrompt.textContent);
    get('[data-roll-copy]').hidden = !draw;
    if (!draw) return;
    get('[data-roll-label]').textContent = 'Rolled ' + draw.roll;
    get('[data-draw]').textContent = draw.card
      ? draw.card === 'word' ? 'Word Card' : 'Wild Card'
      : '+ ' + [...draw.tiles.toUpperCase()].join(' ');
  }

  function showMove(state, move) {
    const key = move ? `${state.id}/${move.round}/${move.actor}/${move.event}` : null;
    if (shownMove === key) return false;
    shownMove = key;
    moveBanner.hidden = !move;
    if (!move) return false;

    const byBoss = move.actor === 'Boss';
    const bossRoll = byBoss && state.events.find(event =>
      event.actor === 'Boss' && event.round === move.round && event.event === 'roll'
    );
    let meta = (byBoss ? 'The Scrambler' : 'You') + ' · Round ' + move.round;
    if (bossRoll && move.event !== 'poison_tick') meta += ' · Rolled ' + bossRoll.roll;
    let title;
    let impact;
    if (move.event === 'attack') {
      title = move.word.toUpperCase();
      impact = move.damage + ' damage · ' + (byBoss ? 'You ' : 'Boss ') + move.target_hp + ' HP';
      if (move.shield_absorbed) impact += ' · ' + move.shield_absorbed + ' blocked';
    } else if (move.event === 'card') {
      meta += move.card === 'word' ? ' · Word Card · ' + move.word.toUpperCase() : ' · Wild Card';
      title = move.title;
      impact = move.applied.join(' ');
    } else if (move.event === 'poison_tick') {
      title = 'Poison damage';
      impact = move.damage + ' damage · ' + move.target_hp + ' HP left';
    } else if (move.event === 'stunned') {
      title = 'Stunned';
      impact = 'Action skipped.';
    } else {
      title = 'Passed';
      impact = byBoss ? 'The boss kept its tiles.' : 'You kept your tiles.';
    }
    moveBanner.dataset.tone = move.card === 'wild' ? 'wild' : byBoss ? 'boss' : 'you';
    get('[data-move-meta]').textContent = meta;
    get('[data-move-title]').textContent = title;
    get('[data-move-impact]').textContent = impact;
    return true;
  }

  function statPop(element, before, after) {
    const hp = after.hp - before.hp;
    const shield = after.shield - before.shield;
    const poisoned = after.poison_turns > (before.poison_turns ?? 0);
    const change = (delta, stat) => (delta > 0 ? '+' : '−') + Math.abs(delta) + ' ' + stat;
    const parts = [];
    if (hp) parts.push(change(hp, 'HP'));
    if (shield) parts.push(change(shield, 'shield'));
    if (!parts.length && after.stunned && !before.stunned) parts.push('Stunned');
    if (!parts.length && poisoned) parts.push('Poisoned');
    element.hidden = !parts.length;
    if (!parts.length) return;
    element.textContent = parts.join(' · ');
    element.dataset.tone = hp < 0 ? 'damage' : hp > 0 ? 'heal' : poisoned ? 'poison' : 'shield';
    element.animate([
      {transform: 'translateY(7px)', opacity: 0.3},
      {transform: 'translateY(-4px)', opacity: 1, offset: 0.28},
      {transform: 'translateY(-9px)', opacity: 1},
    ], {duration: 320, easing: 'ease-out'});
  }

  function animateFighters(event, previous, frame, duration) {
    const youAct = event.actor === 'You';
    const attacking = event.event === 'attack';
    const casting = event.event === 'card';
    const youHurt = frame.player.hp < previous.player.hp || frame.player.shield < previous.player.shield;
    const bossHurt = frame.boss.hp < previous.boss.hp || frame.boss.shield < previous.boss.shield;
    const startTime = performance.now();
    let request;
    function draw(now) {
      const progress = Math.min((now - startTime) / duration, 1);
      const move = Math.round(Math.sin(Math.PI * progress) * (attacking ? 16 : 4));
      const impact = progress > 0.25 && progress < 0.67;
      const recoil = impact ? Math.round(Math.sin(Math.PI * (progress - 0.25) / 0.42) * 6) : 0;
      paintStage({
        youX: (attacking && youAct ? move : 0) - (youHurt ? recoil : 0),
        bossX: (attacking && !youAct ? -move : 0) + (bossHurt ? recoil : 0),
        youY: casting && youAct ? -move : 0,
        bossY: casting && !youAct ? -move : 0,
        youHit: youHurt && impact,
        bossHit: bossHurt && impact,
      });
      if (progress < 1) request = requestAnimationFrame(draw);
    }
    request = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(request);
      paintStage();
    };
  }

  function moveReadingTime(event) {
    if (event.event === 'card') {
      const words = [event.title, ...event.applied].join(' ').trim().split(/\s+/).length;
      return Math.min(4500, Math.max(2400, 400 + words * 180));
    }
    return event.event === 'pass' ? 650 : 1300;
  }

  async function playExchange(before, state) {
    if (!state.exchange?.length || document.hidden) return;
    const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
    roll.hidden = true;
    let previous = before;
    for (const [index, frame] of state.exchange.entries()) {
      if (document.hidden) return;
      const {event} = frame;
      const animated = !motion.matches;
      const moving = ['attack', 'card', 'poison_tick'].includes(event.event);
      const announced = showMove(state, event);
      const shownAt = performance.now();
      if (announced) get('.fight').scrollIntoView({block: 'nearest'});
      if (announced && animated) {
        moveBanner.animate([
          {transform: 'translateY(-20px) scale(.86)', opacity: 0},
          {transform: 'translateY(-12px) scale(1.06)', opacity: 1, offset: 0.38},
          {transform: 'translateY(4px) scale(.99)', opacity: 1, offset: 0.76},
          {transform: 'none', opacity: 1},
        ], {duration: moving ? 390 : 200, easing: 'ease-out'});
      }
      get('[data-turn]').textContent = event.actor === 'You' ? 'Your move' : 'Boss’s move';
      const stop = animated && moving ? animateFighters(event, previous, frame, 440) : null;
      try {
        if (stop) await wait(120);
        if (animated) {
          statPop(youPop, previous.player, frame.player);
          statPop(bossPop, previous.boss, frame.boss);
        }
        showFighter('you', frame.player);
        showFighter('boss', frame.boss);
        if (animated) await wait(moving ? 320 : 210);
      } finally {
        stop?.();
        youPop.hidden = bossPop.hidden = true;
      }
      previous = frame;
      const anotherMove = index + 1 < state.exchange.length || state.phase === 'boss';
      if (announced && anotherMove && !document.hidden) {
        const remaining = moveReadingTime(event) - (performance.now() - shownAt);
        if (remaining > 0) await wait(remaining);
      }
    }
  }

  function battleEntry(event) {
    const actor = event.actor === 'You' ? 'You' : 'The Scrambler';
    const row = document.createElement('li');
    const title = document.createElement('strong');
    row.append(title);
    if (event.event === 'card') {
      title.textContent = actor + ' · ' + event.title;
      if (game.mode !== 'offline' && event.source === 'local') title.textContent += ' · Local effect';
      row.className = 'card-event ' + event.card;
      if (event.flavor) {
        const flavor = document.createElement('p');
        flavor.textContent = event.flavor;
        row.append(flavor);
      }
      const effect = document.createElement('p');
      effect.textContent = event.applied.join(' ');
      row.append(effect);
    } else if (event.event === 'attack') {
      title.textContent = actor + ' · ' + event.word.toUpperCase() + ' · ' + event.damage + ' damage';
      if (event.shield_absorbed) title.textContent += ' · ' + event.shield_absorbed + ' blocked';
    } else if (event.event === 'poison_tick') {
      title.textContent = actor + ' · Poison · ' + event.damage + ' damage';
    } else if (event.event === 'roll') {
      const draw = event.card ? (event.card === 'word' ? 'Word Card' : 'Wild Card')
        : '+ ' + [...event.tiles.toUpperCase()].join(' ');
      title.textContent = actor + ' · Rolled ' + event.roll + ' · ' + draw;
    } else if (event.event === 'fallback') {
      title.textContent = actor + ' · Local ' + event.task + ' used';
    } else if (event.event === 'boss_defeated') {
      title.textContent = 'Boss ' + event.wave + ' defeated · Score ' + event.score;
    } else {
      title.textContent = actor + (event.event === 'stunned' ? ' · Stunned' : ' · Passed');
    }
    return row;
  }

  function render() {
    start.disabled = gameMode.disabled = pending;
    get('[data-start-controls]').hidden = Boolean(game && game.phase !== 'finished');
    start.textContent = game ? 'New fight' : 'Start fight';
    get('[data-console]').hidden = !game || ['next_boss', 'recap', 'finished'].includes(game.phase);
    get('[data-pass-row]').hidden = game?.phase !== 'act';
    const continuation = continuations[game?.phase];
    const nextBoss = game?.phase === 'next_boss';
    roll.hidden = game?.phase !== 'roll' && game?.phase !== 'act';
    roll.disabled = pending || game?.phase !== 'roll';
    resume.hidden = (!continuation && !nextBoss) || pending;
    resume.textContent = nextBoss ? 'Next boss' : continuation?.retry ?? 'Continue';
    get('[data-results]').hidden = game?.phase !== 'finished';
    get('[data-endless-status]').hidden = !game?.endless;
    if (!game) return;

    const canAct = game.phase === 'act' && !pending;
    const stageName = {
      roll: 'Your roll', act: 'Your move', boss: 'Boss’s turn', next_boss: 'Boss defeated',
      recap: 'Fight over', finished: 'Match over',
    };
    get('[data-round]').hidden = false;
    get('[data-round]').textContent = 'Round ' + game.round;
    get('[data-turn]').textContent = pending ? continuation?.status ?? 'Resolving move' : stageName[game.phase];
    get('[data-mode]').hidden = false;
    get('[data-mode]').textContent = game.mode === 'offline' ? 'Offline' : 'Live · ' + game.mode;
    if (game.endless) {
      get('[data-wave]').textContent = 'Wave ' + game.endless.wave;
      get('[data-score]').textContent = 'Score ' + game.endless.score;
    }
    showFighter('you', game.player);
    showFighter('boss', game.boss);
    showChain(game.chain);
    showRoll(game.phase === 'act' ? game.last_roll : null);
    if (!pending) {
      const move = game.events.findLast(event =>
        ['attack', 'card', 'stunned', 'pass', 'poison_tick'].includes(event.event)
        && (!game.endless || event.wave === game.endless.wave)
      );
      showMove(game, move);
    }
    showPool(game.player.tiles);
    input.placeholder = 'Start with ' + game.chain.at(-1).toUpperCase();
    showWord();
    hint.disabled = !canAct || game.hints_left <= 0;
    hint.textContent = 'Hint · ' + game.hints_left + ' left';
    pass.disabled = !canAct;
    wordCard.disabled = !canAct || !game.player.cards.word;
    wildCard.disabled = !canAct || !game.player.cards.wild;
    get('[data-cast]').disabled = pending;
    get('[data-word-count]').textContent = '×' + game.player.cards.word;
    get('[data-wild-count]').textContent = '×' + game.player.cards.wild;
    get('[data-battle]').hidden = !game.events.length;
    get('[data-feed]').replaceChildren(...game.events.slice(-4).reverse().map(battleEntry));

    if (game.phase === 'finished') {
      const result = game.endless
        ? 'Final score ' + game.endless.score + ' · Bosses defeated ' + game.endless.bosses_defeated
        : game.result;
      get('[data-outcome]').textContent = result + ' · ' + game.round + ' rounds';
      get('#result-headline').textContent = game.review.headline;
      get('[data-review]').textContent = game.review.review;
      get('[data-save-error]').hidden = !game.save_error;
      get('[data-downloads]').hidden = !game.saved;
      get('[data-run]').href = '/api/match/' + game.id + '/run.json';
      get('[data-review-file]').href = '/api/match/' + game.id + '/review.txt';
    }
  }

  async function post(url, body) {
    const response = await fetch(url, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    });
    const data = await response.json();
    if (!response.ok) {
      const error = new Error(data.error);
      error.state = data.state;
      throw error;
    }
    return data;
  }

  function postAction(state, action, word = '') {
    return post('/api/match/' + state.id + '/action', {action, word, revision: state.revision});
  }

  async function rollAction(state) {
    if (motion.matches || document.hidden) return postAction(state, 'roll');

    const tumble = die.animate([
      {transform: 'translate(0, 0) rotate(-6deg)'},
      {transform: 'translate(-12px, -18px) rotate(-75deg) scale(1.1)', offset: 0.26},
      {transform: 'translate(14px, -23px) rotate(135deg) scale(1.16)', offset: 0.57},
      {transform: 'translate(0, 0) rotate(354deg)'},
    ], {duration: 460, easing: 'ease-in-out'});
    const faces = [1, 4, 2, 6, 3, 5];
    let step = 0;
    showFace(faces[step++]);
    const cycle = setInterval(() => showFace(faces[step++ % faces.length]), 75);
    try {
      const result = await postAction(state, 'roll');
      if (!result.last_roll) return result;
      await tumble.finished;
      clearInterval(cycle);
      showFace(result.last_roll.roll);
      roll.classList.toggle('card-roll', result.last_roll.roll === 6);
      await die.animate([
        {transform: 'translateY(0) rotate(-6deg) scale(1.09, 0.92)'},
        {transform: 'translateY(-5px) rotate(4deg)', offset: 0.4},
        {transform: 'translateY(0) rotate(-6deg)'},
      ], {duration: 170, easing: 'ease-out'}).finished;
      return result;
    } finally {
      clearInterval(cycle);
      tumble.cancel();
    }
  }

  function revealDraw(draw) {
    if (motion.matches || document.hidden) return;
    if (draw.card) {
      const card = draw.card === 'word' ? wordCard : wildCard;
      card.animate([
        {transform: 'perspective(350px) rotateY(-42deg) scale(0.92)', filter: 'brightness(1.7)'},
        {transform: 'perspective(350px) rotateY(0) scale(1.03)', offset: 0.69},
        {transform: 'none', filter: 'none'},
      ], {duration: 310, easing: 'ease-out'});
      return;
    }
    rack.querySelectorAll('[data-new]').forEach((tile, index) => tile.animate([
      {transform: 'translateY(-13px) scale(0.76)', opacity: 0.22},
      {transform: 'translateY(2px) scale(1.04)', opacity: 1, offset: 0.73},
      {transform: 'none', opacity: 1},
    ], {duration: 250, delay: index * 44, easing: 'ease-out', fill: 'backwards'}));
  }

  async function playTurn(before, data) {
    while (true) {
      const playback = playExchange(before, data);
      const continuation = continuations[data.phase];
      const next = continuation && postAction(data, data.phase).then(
        state => ({state}), error => ({error}),
      );
      try {
        await playback;
      } finally {
        game = data;
      }
      if (!next) return;

      render();
      setNotice(continuation.notice);
      const result = await next;
      if (result.error) throw result.error;
      before = data;
      data = result.state;
    }
  }

  async function send(action, word = '') {
    if (pending) return;
    pending = true;
    render();
    setNotice(action === 'start' ? 'Opening the arena…' : action === 'roll' ? 'Rolling…'
      : action === 'hint' ? 'Looking for a word…' : continuations[action]?.notice ?? 'Resolving your move…');
    let succeeded = false;
    try {
      if (action === 'start') {
        game = await post('/api/start', {game_mode: gameMode.value});
        setNotice('Roll to draw your first tiles or card.');
      } else {
        const before = game;
        const data = action === 'roll' ? await rollAction(game) : await postAction(game, action, word);
        if (action === 'hint') {
          game.hints_left = data.hints_left;
          game.revision = data.revision;
          if (data.hint) input.value = data.hint.toUpperCase();
          setNotice(data.hint ? 'Try ' + data.hint.toUpperCase() + '.' : 'No playable word. You kept your hint.');
        } else {
          await playTurn(before, data);
          if (game.phase === 'finished') {
            setNotice('The fight is over.');
          } else if (game.phase === 'next_boss') {
            setNotice('Boss ' + game.endless.wave + ' defeated. Take on the next boss when you’re ready.');
          } else if (action === 'next_boss') {
            const restored = game.player.hp - before.player.hp;
            setNotice(restored ? 'Recovered ' + restored + ' HP. Roll to face the next boss.' : 'Roll to face the next boss.');
          } else if (action === 'roll' && game.phase === 'act') {
            setNotice('Spell a word, play a card, or pass.');
          } else if (action === 'roll') {
            setNotice('You rolled ' + game.last_roll.roll + '. Stun skipped your move.');
          } else {
            setNotice('Roll for the next turn.');
          }
        }
      }
      if (action !== 'hint') {
        input.value = cue.value = '';
        closeSpell();
      }
      succeeded = true;
    } catch (error) {
      if (error.state) game = error.state;
      setNotice(error instanceof TypeError ? 'The arena connection dropped. Try again.' : error.message, true);
    } finally {
      pending = false;
      render();
      if (succeeded) {
        if (action === 'roll' && game.phase === 'act') revealDraw(game.last_roll);
        if (game.phase === 'act') input.focus();
        if (game.phase === 'roll') roll.focus();
        if (game.phase === 'next_boss') resume.focus();
        if (game.phase === 'finished') start.focus();
      } else if (continuations[game?.phase] || game?.phase === 'next_boss') resume.focus();
    }
  }

  start.addEventListener('click', () => send('start'));
  roll.addEventListener('click', () => send('roll'));
  resume.addEventListener('click', () => send(game.phase));
  hint.addEventListener('click', () => send('hint'));
  pass.addEventListener('click', () => send('pass'));
  wildCard.addEventListener('click', () => send('wild'));
  wordCard.addEventListener('click', () => {
    spell.hidden = !spell.hidden;
    wordCard.setAttribute('aria-expanded', String(!spell.hidden));
    if (!spell.hidden) cue.focus();
  });
  input.addEventListener('input', () => {
    input.value = input.value.toUpperCase().replace(/[^A-Z]/g, '').slice(0, game.player.tiles.length);
    showWord();
  });
  get('[data-attack-form]').addEventListener('submit', (event) => {
    event.preventDefault();
    if (!attack.disabled) send('attack', input.value);
  });
  spell.addEventListener('submit', (event) => {
    event.preventDefault();
    send('word', cue.value);
  });
  render();
})();
