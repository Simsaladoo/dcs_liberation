from PySide6.QtCore import Qt, QEvent
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QLabel, QHBoxLayout, QGroupBox, QPushButton, QToolTip

import qt_ui.uiconstants as CONST
from game import Game
from game.income import Income
from qt_ui.windows.finances.QFinancesMenu import QFinancesMenu


class QBudgetBox(QGroupBox):
    """
    UI Component to display current budget and player's money
    """

    def __init__(self, game: Game):
        super(QBudgetBox, self).__init__("Budget")
        self.setToolTip("Current coalition budget and player income")
        self.setAttribute(Qt.WA_Hover, True)

        self.game = game

        self.finances = QPushButton()
        self.finances.setDisabled(True)
        self.finances.setProperty("style", "btn-primary")
        self.finances.setIcon(CONST.ICONS["Money"])
        self.finances.setToolTip("Open finances menu")
        self.finances.clicked.connect(self.openFinances)

        self.layout = QHBoxLayout()
        self.layout.addWidget(self.finances)
        self.setLayout(self.layout)

    def event(self, event):
        if event.type() == QEvent.HoverMove and self.toolTip():
            QToolTip.showText(QCursor.pos(), self.toolTip(), self)
        elif event.type() == QEvent.HoverLeave:
            QToolTip.hideText()
        return super().event(event)

    def setBudget(self, budget, reward):
        """
        Set the money amount to display
        :param budget: Current money available
        :param reward: Planned reward for next turn
        """
        self.finances.setText(
            str(round(budget, 2)) + "M (+" + str(round(reward, 2)) + "M)"
        )

    def setGame(self, game):
        if game is None:
            return

        self.game = game
        self.setBudget(self.game.blue.budget, Income(self.game, player=True).total)
        self.finances.setEnabled(True)

    def openFinances(self):
        self.subwindow = QFinancesMenu(self.game)
        self.subwindow.show()
