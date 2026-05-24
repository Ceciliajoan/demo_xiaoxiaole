import pygame
import random
import sys

# ── 常量配置 ──────────────────────────────────────────────────
COLS, ROWS = 10, 20
CELL = 32
SIDEBAR = 200
WIDTH  = COLS * CELL + SIDEBAR
HEIGHT = ROWS * CELL

FPS = 60
FALL_INTERVAL = 500   # 初始下落间隔（毫秒）
SPEED_UP      = 30    # 每消一行加速多少毫秒

BLACK  = (0,   0,   0)
WHITE  = (255, 255, 255)
GRAY   = (40,  40,  40)
SILVER = (150, 150, 150)

COLORS = [
    (0,   240, 240),   # I  青
    (240, 240, 0),     # O  黄
    (160, 0,   240),   # T  紫
    (0,   240, 0),     # S  绿
    (240, 0,   0),     # Z  红
    (0,   0,   240),   # J  蓝
    (240, 160, 0),     # L  橙
]

# 7种方块的旋转状态（用相对坐标表示每个格子）
SHAPES = [
    # I
    [[(0,1),(1,1),(2,1),(3,1)],
     [(2,0),(2,1),(2,2),(2,3)]],
    # O
    [[(0,0),(1,0),(0,1),(1,1)]],
    # T
    [[(1,0),(0,1),(1,1),(2,1)],
     [(0,0),(0,1),(1,1),(0,2)],
     [(0,0),(1,0),(2,0),(1,1)],
     [(1,0),(0,1),(1,1),(1,2)]],
    # S
    [[(1,0),(2,0),(0,1),(1,1)],
     [(0,0),(0,1),(1,1),(1,2)]],
    # Z
    [[(0,0),(1,0),(1,1),(2,1)],
     [(1,0),(0,1),(1,1),(0,2)]],
    # J
    [[(0,0),(0,1),(1,1),(2,1)],
     [(0,0),(1,0),(0,1),(0,2)],
     [(0,0),(1,0),(2,0),(2,1)],
     [(1,0),(1,1),(0,2),(1,2)]],
    # L
    [[(2,0),(0,1),(1,1),(2,1)],
     [(0,0),(0,1),(0,2),(1,2)],
     [(0,0),(1,0),(2,0),(0,1)],
     [(0,0),(1,0),(1,1),(1,2)]],
]


# ── 方块类 ────────────────────────────────────────────────────
class Piece:
    def __init__(self, kind=None):
        self.kind  = kind if kind is not None else random.randrange(len(SHAPES))
        self.rot   = 0
        self.x     = COLS // 2 - 2
        self.y     = 0

    def cells(self, dx=0, dy=0, rot=None):
        r = self.rot if rot is None else rot
        return [(self.x + cx + dx, self.y + cy + dy)
                for cx, cy in SHAPES[self.kind][r % len(SHAPES[self.kind])]]

    def color(self):
        return COLORS[self.kind]


# ── 游戏核心 ──────────────────────────────────────────────────
class Tetris:
    def __init__(self):
        self.board   = [[None]*COLS for _ in range(ROWS)]
        self.score   = 0
        self.lines   = 0
        self.level   = 1
        self.over    = False
        self.paused  = False
        self.piece   = Piece()
        self.next    = Piece()
        self.fall_ms = FALL_INTERVAL
        self.timer   = 0

    def valid(self, cells):
        for x, y in cells:
            if x < 0 or x >= COLS or y >= ROWS:
                return False
            if y >= 0 and self.board[y][x] is not None:
                return False
        return True

    def lock(self):
        for x, y in self.piece.cells():
            if y < 0:
                self.over = True
                return
            self.board[y][x] = self.piece.color()
        self._clear_lines()
        self.piece = self.next
        self.next  = Piece()

    def _clear_lines(self):
        full = [r for r in range(ROWS) if all(c is not None for c in self.board[r])]
        n = len(full)
        if n == 0:
            return
        for r in full:
            del self.board[r]
            self.board.insert(0, [None]*COLS)
        self.lines += n
        self.score += [0, 100, 300, 500, 800][n] * self.level
        self.level  = self.lines // 10 + 1
        self.fall_ms = max(100, FALL_INTERVAL - (self.level - 1) * SPEED_UP)

    def move(self, dx, dy):
        cells = self.piece.cells(dx, dy)
        if self.valid(cells):
            self.piece.x += dx
            self.piece.y += dy
            return True
        return False

    def rotate(self):
        new_rot = (self.piece.rot + 1) % len(SHAPES[self.piece.kind])
        cells   = self.piece.cells(rot=new_rot)
        if self.valid(cells):
            self.piece.rot = new_rot
        elif self.valid(self.piece.cells(-1, 0, new_rot)):
            self.piece.x  -= 1
            self.piece.rot = new_rot
        elif self.valid(self.piece.cells(1, 0, new_rot)):
            self.piece.x  += 1
            self.piece.rot = new_rot

    def hard_drop(self):
        while self.move(0, 1):
            pass
        self.lock()

    def ghost_y(self):
        dy = 0
        while self.valid(self.piece.cells(0, dy + 1)):
            dy += 1
        return dy

    def update(self, dt):
        if self.over or self.paused:
            return
        self.timer += dt
        if self.timer >= self.fall_ms:
            self.timer = 0
            if not self.move(0, 1):
                self.lock()


# ── 绘制工具 ──────────────────────────────────────────────────
def draw_cell(surf, x, y, color, alpha=255):
    rect = pygame.Rect(x * CELL, y * CELL, CELL - 1, CELL - 1)
    if alpha < 255:
        s = pygame.Surface((CELL - 1, CELL - 1), pygame.SRCALPHA)
        s.fill((*color, alpha))
        surf.blit(s, rect.topleft)
    else:
        pygame.draw.rect(surf, color, rect)
        pygame.draw.rect(surf, WHITE, rect, 1)


def draw_board(surf, game):
    # 网格背景
    for r in range(ROWS):
        for c in range(COLS):
            pygame.draw.rect(surf, GRAY, (c*CELL, r*CELL, CELL-1, CELL-1))

    # 已锁定方块
    for r in range(ROWS):
        for c in range(COLS):
            col = game.board[r][c]
            if col:
                draw_cell(surf, c, r, col)

    # 幽灵（落点预览）
    ghost_dy = game.ghost_y()
    for x, y in game.piece.cells(0, ghost_dy):
        if y >= 0:
            draw_cell(surf, x, y, game.piece.color(), alpha=60)

    # 当前方块
    for x, y in game.piece.cells():
        if y >= 0:
            draw_cell(surf, x, y, game.piece.color())


def draw_sidebar(surf, font_big, font_sm, game, sidebar_x):
    x = sidebar_x + 10

    def label(text, y, color=WHITE, fnt=None):
        fnt = fnt or font_sm
        surf.blit(fnt.render(text, True, color), (x, y))

    label("TETRIS", 20, (0, 220, 255), font_big)
    label(f"分  数", 80)
    label(str(game.score), 105, (255, 240, 0), font_big)
    label(f"行  数: {game.lines}", 165)
    label(f"等  级: {game.level}", 195)

    # 下一个方块
    label("下一个", 240)
    mini_surf = pygame.Surface((4*CELL, 4*CELL))
    mini_surf.fill(BLACK)
    for cx, cy in game.next.cells():
        draw_cell(mini_surf, cx, cy, game.next.color())
    surf.blit(mini_surf, (x, 265))

    label("操  作", 410)
    for i, t in enumerate(["← → 移动", "↑  旋转", "↓  加速", "空格 直落", "P  暂停", "R  重开"]):
        label(t, 435 + i * 22, SILVER)

    if game.paused:
        label("— 暂停中 —", HEIGHT//2, (255, 100, 100), font_big)
    if game.over:
        label("游戏结束!", HEIGHT//2 - 30, (255, 60, 60), font_big)
        label("按 R 重新开始", HEIGHT//2 + 10)


# ── 主循环 ────────────────────────────────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("俄罗斯方块")
    clock  = pygame.time.Clock()

    font_big = pygame.font.SysFont("Arial", 26, bold=True)
    font_sm  = pygame.font.SysFont("Arial", 18)

    board_surf   = pygame.Surface((COLS * CELL, HEIGHT))
    sidebar_surf = pygame.Surface((SIDEBAR, HEIGHT))

    game = Tetris()

    while True:
        dt = clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    game = Tetris()

                if game.over or game.paused:
                    if event.key == pygame.K_p:
                        game.paused = not game.paused
                    continue

                if event.key == pygame.K_p:
                    game.paused = not game.paused
                elif event.key == pygame.K_LEFT:
                    game.move(-1, 0)
                elif event.key == pygame.K_RIGHT:
                    game.move(1, 0)
                elif event.key == pygame.K_DOWN:
                    game.move(0, 1)
                elif event.key == pygame.K_UP:
                    game.rotate()
                elif event.key == pygame.K_SPACE:
                    game.hard_drop()

        game.update(dt)

        # 绘制
        board_surf.fill(BLACK)
        sidebar_surf.fill((20, 20, 30))
        draw_board(board_surf, game)
        draw_sidebar(sidebar_surf, font_big, font_sm, game, 0)

        screen.blit(board_surf,   (0, 0))
        screen.blit(sidebar_surf, (COLS * CELL, 0))
        pygame.display.flip()


if __name__ == "__main__":
    main()
