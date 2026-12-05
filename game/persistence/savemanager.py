from __future__ import annotations

import logging
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from qt_ui import liberation_install
from .paths import save_dir
from .savegamebundle import SaveGameBundle

if TYPE_CHECKING:
    from game.game import Game


class SaveManager:
    # Keep this many numbered backups of each autosave. .1 is always the newest.
    MAX_BACKUPS = 10

    def __init__(self, game: Game) -> None:
        self.game = game
        self.player_save_location: Path | None = None
        self.last_saved_bundle: SaveGameBundle | None = None

    @property
    def autosave_path(self) -> Path:
        # This is a property rather than a member because it's one less thing we need to
        # update when loading a save that may have been copied from another machine.
        return self.default_save_directory() / "autosave.liberation.zip"

    def _backup_path(self, bundle_path: Path, index: int) -> Path:
        """Return the path for numbered backup *index* of *bundle_path*.

        Backups are stored in a per-save subfolder, zero-padded:
            autosave_backups/autosave.liberation.0001.zip  (newest)
            autosave_backups/autosave.liberation.0002.zip
            ...
        """
        name = bundle_path.name
        if name.endswith(".liberation.zip"):
            base = name[: -len(".liberation.zip")]
            backup_dir = bundle_path.parent / f"{base}_backups"
            return backup_dir / f"{base}.liberation.{index:04d}.zip"
        # Fallback for any other naming scheme
        backup_dir = bundle_path.parent / f"{bundle_path.stem}_backups"
        return backup_dir / f"{bundle_path.stem}.{index:04d}{bundle_path.suffix}"

    def _create_backup(self, bundle_path: Path) -> None:
        """Create a numbered backup of *bundle_path*, rotating older backups.

        Backups are stored in a per-save subfolder next to the bundle as:
            autosave_backups/autosave.liberation.0001.zip  (newest)
            autosave_backups/autosave.liberation.0002.zip
            ...
            autosave_backups/autosave.liberation.0010.zip (oldest)
        """
        if not bundle_path.exists():
            return

        # Ensure the backup subfolder exists.
        backup_path = self._backup_path(bundle_path, 1)
        backup_path.parent.mkdir(parents=True, exist_ok=True)

        # Drop the oldest backup if we are at capacity.
        oldest = self._backup_path(bundle_path, self.MAX_BACKUPS)
        if oldest.exists():
            oldest.unlink()

        # Shift existing backups up by one (N -> N+1), highest first so we don't clobber.
        for i in range(self.MAX_BACKUPS - 1, 0, -1):
            src = self._backup_path(bundle_path, i)
            dst = self._backup_path(bundle_path, i + 1)
            if src.exists():
                src.replace(dst)

        # Copy the current bundle in as the newest backup.
        shutil.copy2(bundle_path, self._backup_path(bundle_path, 1))
        logging.info("Created save backup %s", self._backup_path(bundle_path, 1))

    def get_available_backups(
        self, bundle_path: Path | None = None
    ) -> list[Path]:
        """Return existing numbered backups for *bundle_path*, newest (.1) first."""
        if bundle_path is None:
            bundle_path = self.default_save_bundle.bundle_path
        backups: list[Path] = []
        for i in range(1, self.MAX_BACKUPS + 1):
            backup_path = self._backup_path(bundle_path, i)
            if backup_path.exists():
                backups.append(backup_path)
        return backups

    def load_backup(self, backup_path: Path) -> Game:
        """Load a game from a numbered backup bundle."""
        return self.load_player_save(backup_path)

    @property
    def default_save_location(self) -> Path:
        if self.player_save_location is not None:
            return self.player_save_location
        return self.autosave_path

    @property
    def default_save_bundle(self) -> SaveGameBundle:
        return SaveGameBundle(self.default_save_location)

    def save_player(self, override_destination: Path | None = None) -> None:
        copy_from = self.last_saved_bundle
        with self._save_bundle_context(override_destination) as bundle:
            self.player_save_location = bundle.bundle_path
            bundle.save_player(self.game, copy_from)
            liberation_install.setup_last_save_file(str(bundle.bundle_path))
            liberation_install.save_config()
        self._create_backup(bundle.bundle_path)

    def save_last_turn(self) -> None:
        with self._save_bundle_context() as bundle:
            bundle.save_last_turn(self.game)
        self._create_backup(bundle.bundle_path)

    def save_start_of_turn(self) -> None:
        with self._save_bundle_context() as bundle:
            bundle.save_start_of_turn(self.game)
        self._create_backup(bundle.bundle_path)

    def save_pre_sim_checkpoint(self) -> None:
        with self._save_bundle_context() as bundle:
            bundle.save_pre_sim_checkpoint(self.game)
        self._create_backup(bundle.bundle_path)

    def set_loaded_from(self, bundle: SaveGameBundle) -> None:
        """Reconfigures this save manager based on the loaded game.

        The SaveManager is persisted to Game, including details like the last saved path
        and bundle details. This data is no longer valid if the save was moved manually
        (such as from one machine to another), so it needs to be replaced with the load
        location.

        This should only be called by SaveGameBundle after a game load.
        """
        self.player_save_location = bundle.bundle_path
        self.last_saved_bundle = bundle

    @contextmanager
    def _save_bundle_context(
        self, override_destination: Path | None = None
    ) -> Iterator[SaveGameBundle]:
        if override_destination is not None:
            bundle = SaveGameBundle(override_destination)
        else:
            bundle = self.default_save_bundle

        previous_saved_bundle = self.last_saved_bundle
        try:
            self.last_saved_bundle = bundle
            yield bundle
        except Exception:
            self.last_saved_bundle = previous_saved_bundle
            raise

    def load_pre_sim_checkpoint(self) -> Game:
        return self.default_save_bundle.load_pre_sim_checkpoint()

    @staticmethod
    def load_last_turn(bundle_path: Path) -> Game:
        return SaveGameBundle(bundle_path).load_last_turn()

    @staticmethod
    def load_start_of_turn(bundle_path: Path) -> Game:
        return SaveGameBundle(bundle_path).load_start_of_turn()

    @staticmethod
    def load_player_save(bundle_path: Path) -> Game:
        return SaveGameBundle(bundle_path).load_player()

    @staticmethod
    def default_save_directory() -> Path:
        return save_dir()
