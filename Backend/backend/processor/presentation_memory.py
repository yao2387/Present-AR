class PresentationSlideSet:
    def __init__(self, slide_set: dict):
        """
        Initialize with a presentation_slide_set dict.
        Expected keys: 'slides' (list of slide dicts), 'overall_summary' (str).
        """
        if "slides" not in slide_set or "overall_summary" not in slide_set:
            raise ValueError("Invalid slide_set structure. Must contain 'slides' and 'overall_summary'.")
        
        self.slides = slide_set["slides"]
        self.overall_summary = slide_set["overall_summary"]

    def get_slide(self, slide_number: int) -> dict | None:
        """
        Retrieve a slide by its slide_number.
        Returns None if not found.
        """
        for slide in self.slides:
            if slide.get("slide_number") == slide_number:
                return slide
        return None

    def get_slide_by_index(self, index: int) -> dict | None:
        """
        Retrieve a slide by its index in the slides list.
        Returns None if index is out of bounds.
        """
        if 0 <= index < len(self.slides):
            return self.slides[index]
        return None

    def get_overall_summary(self) -> str:
        """
        Retrieve the overall_summary of the presentation.
        """
        return self.overall_summary
    
    def get_total_slides(self) -> int:
        """
        Get the total number of slides.
        """
        return len(self.slides)