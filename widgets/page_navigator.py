from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QInputDialog

class PageNavigator(QWidget):
    pageChanged = Signal(int)
    """Also called when the number of pages is changed."""
    
    def __init__(self, pages: int = 1, parent: QWidget = None):
        super().__init__(parent)
        
        self._pages = pages
        self._current_page = 1
        
        self.btn_left = QPushButton("←")
        self.btn_right = QPushButton("→")
        self.btn_left.clicked.connect(self._page_left)
        self.btn_right.clicked.connect(self._page_right)
        self.pageChanged.connect(lambda page: self.btn_left.setDisabled(page == 1))
        self.pageChanged.connect(lambda page: self.btn_right.setDisabled(page == self._pages))
        
        self._layout = QHBoxLayout(self)
        self._layout.addWidget(self.btn_left)
        self._layout.addWidget(self.btn_right)
        
        self._rebuild_buttons()
        self.pageChanged.emit(self._current_page)
        
    def _rebuild_buttons(self) -> None:
        # Remove all buttons except the left right buttons
        while self._layout.count() > 2:
            item = self._layout.takeAt(1)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        # Now add the page buttons at position 1 (after btn_left, before btn_right)
        insert_pos = 1
        
        # All pages
        if self._pages <= 5:
            for i in range(self._pages):
                btn = QPushButton(str(i+1))
                btn.setCheckable(True)
                if i+1 == self._current_page:
                    btn.setChecked(True)
                btn.clicked.connect(lambda checked=False, page=i+1: self.set_current_page(page))
                self._layout.insertWidget(insert_pos, btn)
                insert_pos += 1
        # First and last page, current page and pages around it, and page input button(s)
        else:
            btn_first_page = QPushButton("1")
            btn_first_page.setCheckable(True)
            if 1 == self._current_page:
                btn_first_page.setChecked(True)
            btn_first_page.clicked.connect(lambda: self.set_current_page(1))
            self._layout.insertWidget(insert_pos, btn_first_page)
            insert_pos += 1
            
            # Current page and pages around it
            if self._pages > 2:
                centered_page = max(3, min(self._pages - 2, self._current_page))
                if centered_page > 3: # Page input button
                    input_btn = QPushButton("...")
                    input_btn.clicked.connect(self._open_page_input)
                    
                    self._layout.insertWidget(insert_pos, input_btn)
                    insert_pos += 1
                for i in range(centered_page - 1, centered_page + 2):
                    btn = QPushButton(str(i))
                    btn.setCheckable(True)
                    if i == self._current_page:
                        btn.setChecked(True)
                    btn.clicked.connect(lambda checked=False, page=i: self.set_current_page(page))
                    
                    self._layout.insertWidget(insert_pos, btn)
                    insert_pos += 1
                if centered_page < self._pages - 2: # Page input button
                    input_btn = QPushButton("...")
                    input_btn.clicked.connect(self._open_page_input)
                    
                    self._layout.insertWidget(insert_pos, input_btn)
                    insert_pos += 1
            
            btn_last_page = QPushButton(str(self._pages))
            btn_last_page.setCheckable(True)
            if self._pages == self._current_page:
                btn_last_page.setChecked(True)
            btn_last_page.clicked.connect(lambda: self.set_current_page(self._pages))
            self._layout.insertWidget(insert_pos, btn_last_page)
            insert_pos += 1
        
    def set_current_page(self, page: int) -> None:
        self._current_page = page
        self._rebuild_buttons()
        
        self.pageChanged.emit(self._current_page)
    
    def set_pages(self, pages: int) -> None:
        prev_pages = self._pages
        self._pages = pages
        if self._current_page > self._pages:
            self.set_current_page(self._pages) # Rebuilds the buttons
        else:
            self._rebuild_buttons()
            if pages != prev_pages:
                self.pageChanged.emit(self._current_page)
    
    def _page_left(self) -> None:
        self.set_current_page(max(1, self._current_page - 1))
    
    def _page_right(self) -> None:
        self.set_current_page(min(self._pages, self._current_page + 1))
        
    def _open_page_input(self) -> None:
        current = self._current_page
        page, ok = QInputDialog.getInt(
            self,
            "Go to page",
            "Page:",
            value=current,
            minValue=1,
            maxValue=self._pages
        )
        if ok:
            self.set_current_page(page)        