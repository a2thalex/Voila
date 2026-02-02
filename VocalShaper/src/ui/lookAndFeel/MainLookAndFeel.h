#pragma once

#include <JuceHeader.h>

class MainLookAndFeel : public juce::LookAndFeel_V4 {
public:
	/** Material Design Constants */
	static constexpr float cornerRadiusSmall = 4.0f;
	static constexpr float cornerRadiusMedium = 8.0f;
	static constexpr float cornerRadiusLarge = 12.0f;

	MainLookAndFeel();

	void drawTableHeaderColumn(juce::Graphics& g, juce::TableHeaderComponent& header,
		const juce::String& columnName, int columnId,
		int width, int height, bool isMouseOver, bool isMouseDown,
		int columnFlags) override;

	void drawPopupMenuBackground(juce::Graphics& g, int width, int height) override;
	void drawPopupMenuItem(juce::Graphics& g, const juce::Rectangle<int>& area,
		const bool isSeparator, const bool isActive,
		const bool isHighlighted, const bool isTicked,
		const bool hasSubMenu, const juce::String& text,
		const juce::String& shortcutKeyText,
		const juce::Drawable* icon, const juce::Colour* const textColourToUse) override;

	juce::Font getTextButtonFont(juce::TextButton& b, int) override;

	/** Material Button Styling */
	void drawButtonBackground(juce::Graphics& g, juce::Button& button,
		const juce::Colour& backgroundColour,
		bool shouldDrawButtonAsHighlighted, bool shouldDrawButtonAsDown) override;

	/** Material ComboBox Styling */
	void drawComboBox(juce::Graphics& g, int width, int height, bool isButtonDown,
		int buttonX, int buttonY, int buttonW, int buttonH, juce::ComboBox& box) override;

	/** Material Linear Slider Styling */
	void drawLinearSlider(juce::Graphics& g, int x, int y, int width, int height,
		float sliderPos, float minSliderPos, float maxSliderPos,
		const juce::Slider::SliderStyle style, juce::Slider& slider) override;

	void drawCallOutBoxBackground(
		juce::CallOutBox&, juce::Graphics&, const juce::Path&, juce::Image&) override;
	int getCallOutBoxBorderSize(const juce::CallOutBox&) override;
	float getCallOutBoxCornerSize(const juce::CallOutBox&) override;

	juce::Rectangle<int> getTooltipBounds(const juce::String& tipText,
		juce::Point<int> screenPos, juce::Rectangle<int> parentArea) override;
	void drawTooltip(juce::Graphics&, const juce::String& text, int width, int height) override;

private:
	JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(MainLookAndFeel)
};
