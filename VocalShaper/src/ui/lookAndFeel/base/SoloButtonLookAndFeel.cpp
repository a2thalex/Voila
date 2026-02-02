#include "SoloButtonLookAndFeel.h"
#include "../../misc/ColorMap.h"

SoloButtonLookAndFeel::SoloButtonLookAndFeel()
	: MainLookAndFeel() {
	/** Button - Material Blue for Solo */
	this->setColour(juce::TextButton::ColourIds::buttonColourId,
		ColorMap::getInstance()->get("ThemeColorB2"));
	this->setColour(juce::TextButton::ColourIds::buttonOnColourId,
		juce::Colour(0xFF2196F3).withAlpha(0.87f));  /** Material Blue 500 */
	this->setColour(juce::TextButton::ColourIds::textColourOffId,
		ColorMap::getInstance()->get("ThemeColorB8"));
	this->setColour(juce::TextButton::ColourIds::textColourOnId,
		ColorMap::getInstance()->get("ThemeColorB10"));
}
