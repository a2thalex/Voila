#include "RecButtonLookAndFeel.h"
#include "../../misc/ColorMap.h"

RecButtonLookAndFeel::RecButtonLookAndFeel()
	: MainLookAndFeel() {
	/** Button - Material Red for Record */
	this->setColour(juce::TextButton::ColourIds::buttonColourId,
		ColorMap::getInstance()->get("ThemeColorB2"));
	this->setColour(juce::TextButton::ColourIds::buttonOnColourId,
		juce::Colour(0xFFF44336).withAlpha(0.87f));  /** Material Red 500 */
	this->setColour(juce::TextButton::ColourIds::textColourOffId,
		ColorMap::getInstance()->get("ThemeColorB8"));
	this->setColour(juce::TextButton::ColourIds::textColourOnId,
		ColorMap::getInstance()->get("ThemeColorB10"));
}
